from datetime import date

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.charge.models.fee.fee import Fee
from ampa_manager.charge.models.membership_receipt import MembershipReceipt
from ampa_manager.charge.models.membership_remittance import MembershipRemittance
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.factories import ACTIVE_YEAR, create_active_course, create_family
from ampa_manager.tests.mail_settings import TEST_RECIPIENT, use_memory_mail


class TestGenerateMembersRemittanceView(TestCase):
    URL = 'generate_members_remittance'
    VALID_DATA = {'active_course_fee': 30, 'payment_date': '07/10/2025'}

    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()

    def add_member(self, **fields):
        family = create_family('García', **fields)
        Membership.objects.create(family=family, academic_course=self.course)
        return family

    def test_page_loads_without_a_previous_course(self):
        response = self.client.get(reverse(self.URL))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['last_course_fee'], 0)
        self.assertEqual(response.context['last_course_members_count'], 0)

    def test_page_shows_previous_course_data(self):
        previous_course = AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1)
        Fee.objects.create(academic_course=previous_course, amount=20)

        response = self.client.get(reverse(self.URL))

        self.assertEqual(response.context['last_course_fee'], 20)

    def test_post_generates_the_remittance_and_updates_the_fee(self):
        family = self.add_member()
        Fee.objects.create(academic_course=self.course, amount=20)

        response = self.client.post(reverse(self.URL), self.VALID_DATA)

        remittance = MembershipRemittance.objects.get()
        self.assertEqual(remittance.payment_date, date(2025, 10, 7))
        self.assertEqual(remittance.receipts.get().family, family)
        self.assertEqual(Fee.objects.get(academic_course=self.course).amount, 30)
        self.assertEqual(response.context['remittance_instance_url'], remittance.get_admin_url())

    def test_post_shows_the_reason_when_it_can_not_be_generated(self):
        self.add_member(bic=None)

        response = self.client.post(reverse(self.URL), self.VALID_DATA)

        self.assertIn('bic=without', response.context['error'])
        self.assertEqual(MembershipRemittance.objects.count(), 0)

    def test_post_with_invalid_form_does_not_generate_anything(self):
        self.add_member()

        self.client.post(reverse(self.URL), {'active_course_fee': 30})

        self.assertEqual(MembershipRemittance.objects.count(), 0)


@use_memory_mail
class TestNotifyViews(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.family = create_family('García', email='garcia@example.com')
        Membership.objects.create(
            family=cls.family, academic_course=AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1))

    def create_remittance(self, payment_date):
        Fee.objects.create(academic_course=self.course, amount=30)
        remittance = MembershipRemittance.objects.create(course=self.course, payment_date=payment_date)
        MembershipReceipt.objects.create(
            remittance=remittance, family=self.family, holder=self.family.membership_holder)

    def recipients_after_post(self, view_name: str, query: str = ''):
        response = self.client.post(reverse(view_name) + query)
        self.assertEqual(response.status_code, 200)
        return [message.bcc for message in mail.outbox]

    def test_pages_load(self):
        for view_name in ('notify_members_campaign', 'open_members_campaign', 'notify_members_remittance'):
            with self.subTest(view_name):
                self.assertEqual(self.client.get(reverse(view_name)).status_code, 200)

    def test_campaign_notifies_families(self):
        self.assertEqual(self.recipients_after_post('notify_members_campaign'), [['garcia@example.com']])

    def test_campaign_test_does_not_notify_families(self):
        self.assertEqual(
            self.recipients_after_post('notify_members_campaign', '?test=true'), [[TEST_RECIPIENT]] * 3)

    def test_remittance_notifies_families(self):
        self.create_remittance(date(2025, 10, 7))

        self.assertEqual(self.recipients_after_post('notify_members_remittance'), [['garcia@example.com']])

    def test_remittance_test_does_not_notify_families(self):
        self.create_remittance(date(2025, 10, 7))

        self.assertEqual(self.recipients_after_post('notify_members_remittance', '?test=true'), [[TEST_RECIPIENT]])

    def test_remittance_without_payment_date_shows_the_error(self):
        self.create_remittance(None)

        response = self.client.post(reverse('notify_members_remittance'))

        self.assertContains(response, 'La remesa no tiene fecha de pago')
        self.assertEqual(mail.outbox, [])

    def test_nothing_is_sent_without_remittance(self):
        self.assertEqual(self.recipients_after_post('notify_members_remittance'), [])
