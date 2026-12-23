from decimal import Decimal

from django.test import TestCase

from ampa_manager.activity.models.after_school.after_school import AfterSchool
from ampa_manager.activity.models.after_school.after_school_edition import AfterSchoolEdition
from ampa_manager.activity.models.after_school.after_school_registration import AfterSchoolRegistration
from ampa_manager.activity.models.funding import Funding
from ampa_manager.activity.use_cases.importers.after_school_edition_importer import AfterSchoolEditionImporter
from ampa_manager.activity.use_cases.importers.after_school_registration_importer import AfterSchoolRegistrationImporter
from ampa_manager.activity.use_cases.importers.import_model_result import ImportModelResult
from ampa_manager.tests.factories import create_active_course, create_after_school_edition, create_family, \
    create_holder, register_in_after_school


class TestAfterSchoolEditionImporter(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.after_school = AfterSchool.objects.create(name='Ajedrez', funding=Funding.NO_FUNDING)

    def import_edition(self, price_for_member=10.1, price_for_no_member=20.35, period='Lunes') -> ImportModelResult:
        return AfterSchoolEditionImporter(
            after_school=self.after_school, academic_course=self.course, code='AJE', period=period,
            timetable='17:00-18:00', levels='LH1-LH3', price_for_member=price_for_member,
            price_for_no_member=price_for_no_member).import_edition()

    def test_creates_the_edition_with_its_levels(self):
        self.assertEqual(self.import_edition().state, ImportModelResult.CREATED)

        edition = AfterSchoolEdition.objects.get()
        self.assertEqual(edition.levels, 'LH1-LH3')
        self.assertEqual(edition.price_for_member, Decimal('10.10'))
        self.assertEqual(edition.price_for_no_member, Decimal('20.35'))

    def test_importing_the_same_prices_does_not_modify_the_edition(self):
        self.import_edition()

        self.assertEqual(self.import_edition().state, ImportModelResult.NOT_MODIFIED)

    def test_updates_only_the_changed_price(self):
        self.import_edition()

        result = self.import_edition(price_for_member=12.5)

        self.assertEqual(result.state, ImportModelResult.UPDATED)
        self.assertEqual(len(result.modified_fields), 1)
        self.assertEqual(AfterSchoolEdition.objects.get().price_for_member, Decimal('12.50'))

    def test_missing_data_is_an_error(self):
        for data in ({'period': None}, {'price_for_member': None}, {'price_for_no_member': 'gratis'}):
            with self.subTest(data):
                self.assertEqual(self.import_edition(**data).state, ImportModelResult.ERROR)
        self.assertEqual(AfterSchoolEdition.objects.count(), 0)


class TestAfterSchoolRegistrationImporter(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.edition = create_after_school_edition(create_active_course())
        cls.family = create_family('García')
        cls.child = cls.family.child_set.get()

    def import_registration(self, holder) -> ImportModelResult:
        return AfterSchoolRegistrationImporter(self.edition, holder, self.child).import_registration()

    def test_creates_the_registration(self):
        result = self.import_registration(self.family.membership_holder)

        self.assertEqual(result.state, ImportModelResult.CREATED)
        self.assertEqual(AfterSchoolRegistration.objects.get().child, self.child)

    def test_new_holder_is_saved(self):
        registration = register_in_after_school(self.edition, self.family)
        new_holder = create_holder(self.family.parents.get())

        result = self.import_registration(new_holder)

        registration.refresh_from_db()
        self.assertEqual(result.state, ImportModelResult.UPDATED)
        self.assertEqual(registration.holder, new_holder)

    def test_same_holder_does_not_modify_the_registration(self):
        register_in_after_school(self.edition, self.family)

        self.assertEqual(
            self.import_registration(self.family.membership_holder).state, ImportModelResult.NOT_MODIFIED)

    def test_missing_holder_is_an_error(self):
        self.assertEqual(self.import_registration(None).state, ImportModelResult.ERROR)
