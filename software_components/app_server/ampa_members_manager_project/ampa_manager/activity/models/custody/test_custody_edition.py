from decimal import Decimal

from django.db import IntegrityError
from django.test import TestCase
from model_bakery import baker

from ampa_manager.activity.models.custody.custody_edition import CustodyEdition
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.factories import create_active_course, create_custody_edition, create_family, \
    register_in_custody


class TestCustodyEdition(TestCase):
    def test_meet_a_constraint(self):
        baker.make(CustodyEdition)

        custody_edition: CustodyEdition = baker.make(CustodyEdition)

        self.assertIsNotNone(custody_edition)

    def test_no_meet_a_constraint(self):
        custody_edition: CustodyEdition = baker.make(CustodyEdition)

        with self.assertRaises(IntegrityError):
            baker.make(
                CustodyEdition, academic_course=custody_edition.academic_course,
                period=custody_edition.period, cycle=custody_edition.cycle)


class TestCustodyEditionPrices(TestCase):
    """Default settings: up to 80% of the days are charged and non members pay 27% more"""

    @classmethod
    def setUpTestData(cls):
        course = create_active_course()
        cls.edition = create_custody_edition(course, cost=100, days_with_service=20)
        member = create_family('Socia')
        Membership.objects.create(family=member, academic_course=course)
        register_in_custody(cls.edition, member, assisted_days=10)
        register_in_custody(cls.edition, create_family('No socia'), assisted_days=20)
        cls.without_cost = create_custody_edition(course, period='Noviembre', cost=None)
        cls.without_registrations = create_custody_edition(course, period='Diciembre', cost=100)

    def test_assisted_days_are_topped(self):
        self.assertEqual(self.edition.max_days_for_charge, 16)
        self.assertEqual(self.edition.get_assisted_days(members=True, topped=True), 10)
        self.assertEqual(self.edition.get_assisted_days(members=False, topped=True), 16)
        self.assertEqual(self.edition.get_assisted_days(members=False, topped=False), 20)

    def test_charged_uses_topped_days(self):
        self.assertEqual(self.edition.charged, 10 * 2 + 16 * 3)

    def test_registrations_counts(self):
        self.assertEqual(self.edition.members_registrations_count, 1)
        self.assertEqual(self.edition.no_members_registrations_count, 1)
        self.assertEqual(self.edition.registrations_count, 2)

    def test_calculated_prices_cover_the_cost(self):
        self.assertTrue(CustodyEdition.calculate_prices_from_multiple_editions(self.editions(self.edition)))

        self.edition.refresh_from_db()
        self.assertEqual(self.edition.price_for_member, Decimal('3.32'))
        self.assertEqual(self.edition.price_for_no_member, Decimal('4.24'))
        self.assertGreaterEqual(self.edition.charged, self.edition.cost)

    def test_is_ready_only_with_cost_and_registrations(self):
        for edition, ready in ((self.edition, True), (self.without_cost, False), (self.without_registrations, False)):
            with self.subTest(edition.period):
                self.assertEqual(CustodyEdition.are_ready_to_calculate_prices(self.editions(edition)), ready)

    def test_are_not_ready_when_any_edition_is_not(self):
        self.assertFalse(CustodyEdition.are_ready_to_calculate_prices(self.editions(self.edition, self.without_cost)))

    @staticmethod
    def editions(*editions):
        return CustodyEdition.objects.filter(id__in=[edition.id for edition in editions])
