from datetime import date

from django.core import mail
from django.test import override_settings

from ampa_manager.charge.models.after_school_charge.after_school_receipt import AfterSchoolReceipt
from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.models.fee.fee import Fee
from ampa_manager.charge.models.membership_receipt import MembershipReceipt
from ampa_manager.charge.models.membership_remittance import MembershipRemittance
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.admin_test_case import AdminTestCase
from ampa_manager.tests.factories import create_active_course, create_after_school_edition, create_family, \
    register_in_after_school
from ampa_manager.tests.mail_settings import TEST_RECIPIENT, use_memory_mail

FILLED = {'name': 'Cuota', 'concept': 'Cuota', 'sepa_id': '2025/001', 'payment_date': date(2025, 10, 7)}


@use_memory_mail
class TestAfterSchoolRemittanceAdmin(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        edition = create_after_school_edition(create_active_course())
        cls.family = create_family('García', email='garcia@example.com')
        cls.remittance = AfterSchoolRemittance.objects.create(**FILLED)
        AfterSchoolReceipt.objects.create(
            amount=12.5, remittance=cls.remittance,
            after_school_registration=register_in_after_school(edition, cls.family))

    def test_notify_sends_email_to_families(self):
        response = self.run_action('notify_remittance_first_fee', self.remittance)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([message.bcc for message in mail.outbox], [['garcia@example.com']])

    def test_test_notify_sends_email_only_to_the_test_recipient(self):
        self.run_action('test_notify_remittance_first_fee', self.remittance)

        self.assertEqual([message.bcc for message in mail.outbox], [[TEST_RECIPIENT]])

    @override_settings(EMAIL_HOST_USER=None)
    def test_notification_error_is_shown_as_html(self):
        response = self.run_action('notify_remittance_first_fee', self.remittance)

        self.assertContains(response, '<li>Error: Email settings not configured</li>')

    def test_exports_the_sepa_file(self):
        response = self.run_action('download_membership_remittance_sepa_file', self.remittance)

        self.assertEqual(response['Content-Type'], 'text/xml')
        self.assertIn(self.family.membership_holder.bank_account.iban, response.content.decode())
        self.assertIn('12.50', response.content.decode())

    def test_does_not_export_a_remittance_that_is_not_filled(self):
        response = self.run_action(
            'download_membership_remittance_sepa_file', AfterSchoolRemittance.objects.create(name='Sin fecha'))

        self.assertEqual(response['Content-Type'], 'text/html; charset=utf-8')
        self.assertEqual(len(self.messages_of(response)), 1)

    def test_receipts_can_be_filtered_by_family(self):
        other = create_family('Ruiz')
        url = self.admin_url(AfterSchoolReceipt, 'changelist')

        for family, expected in ((self.family, 1), (other, 0)):
            with self.subTest(family.surnames):
                response = self.client.get(url, {'family': family.id})
                self.assertEqual(response.context['cl'].result_count, expected)


@use_memory_mail
class TestMembershipRemittanceAdmin(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        Fee.objects.create(academic_course=cls.course, amount=25)
        cls.family = create_family('García', email='garcia@example.com')
        Membership.objects.create(family=cls.family, academic_course=cls.course)
        cls.remittance = MembershipRemittance.objects.create(course=cls.course, **FILLED)

    def test_create_remittance_includes_only_members_without_receipt(self):
        self.run_action('create_remittance', self.remittance)

        created = MembershipRemittance.objects.exclude(id=self.remittance.id).get()
        self.assertEqual(created.receipts.get().family, self.family)
        self.assertIsNone(created.payment_date)

        self.run_action('create_remittance', self.remittance)
        self.assertEqual(MembershipRemittance.objects.count(), 2)

    def test_create_remittance_reports_missing_bic(self):
        no_bic = create_family('Sin BIC', bic=None)
        Membership.objects.create(family=no_bic, academic_course=self.course)

        response = self.run_action('create_remittance', self.remittance)

        self.assertIn('bic=without', self.messages_of(response)[0])
        self.assertEqual(MembershipRemittance.objects.count(), 1)

    def test_exports_the_sepa_file(self):
        self.add_receipt()

        response = self.run_action('download_membership_remittance_sepa_file', self.remittance)

        self.assertEqual(response['Content-Type'], 'text/xml')
        self.assertIn('25.00', response.content.decode())

    def test_notify_families(self):
        self.add_receipt()

        self.run_action('notify_families', self.remittance)

        self.assertEqual([message.bcc for message in mail.outbox], [['garcia@example.com']])

    def test_notification_without_payment_date_shows_the_error_as_html(self):
        remittance = MembershipRemittance.objects.create(course=self.course, name='Sin fecha')

        response = self.run_action('notify_families', remittance)

        self.assertContains(response, '<li>Error: La remesa no tiene fecha de pago</li>')
        self.assertEqual(mail.outbox, [])

    def add_receipt(self):
        MembershipReceipt.objects.create(
            remittance=self.remittance, family=self.family, holder=self.family.membership_holder)
