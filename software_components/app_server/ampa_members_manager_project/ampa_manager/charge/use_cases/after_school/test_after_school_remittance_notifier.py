from datetime import date

from django.core import mail
from django.test import TestCase, override_settings

from ampa_manager.charge.models.after_school_charge.after_school_receipt import AfterSchoolReceipt
from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.use_cases.after_school.after_school_remittance_notifier import AfterSchoolRemittanceNotifier
from ampa_manager.tests.factories import create_active_course, create_after_school_edition, create_family, \
    register_in_after_school
from ampa_manager.tests.mail_settings import TEST_RECIPIENT, use_memory_mail


@use_memory_mail
class TestAfterSchoolRemittanceNotifier(TestCase):
    @classmethod
    def setUpTestData(cls):
        course = create_active_course()
        monday = create_after_school_edition(course)
        tuesday = create_after_school_edition(course, period='Martes')
        cls.remittance = AfterSchoolRemittance.objects.create(payment_date=date(2025, 10, 7))
        family = create_family('García', email='garcia@example.com', secondary_email='garcia2@example.com')
        without_email = create_family('Ruiz')
        for edition, registered in ((monday, family), (tuesday, family), (monday, without_email)):
            AfterSchoolReceipt.objects.create(
                amount=10, remittance=cls.remittance, after_school_registration=register_in_after_school(edition, registered))

    def notifier(self, notify_type=AfterSchoolRemittanceNotifier.TYPE_FIRST_FEE) -> AfterSchoolRemittanceNotifier:
        return AfterSchoolRemittanceNotifier(self.remittance, notify_type)

    def test_sends_one_email_to_all_families_without_repeating_addresses(self):
        result = self.notifier().notify()

        self.assertIsNone(result.error)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [])
        self.assertEqual(mail.outbox[0].bcc, ['garcia@example.com', 'garcia2@example.com'])

    def test_text_depends_on_the_notification_type(self):
        for notify_type, text in (
                (AfterSchoolRemittanceNotifier.TYPE_ENROLLMENT, 'la matrícula'),
                (AfterSchoolRemittanceNotifier.TYPE_FIRST_FEE, 'la primera cuota'),
                (AfterSchoolRemittanceNotifier.TYPE_LAST_FEE, 'la última cuota')):
            with self.subTest(notify_type):
                mail.outbox.clear()
                self.notifier(notify_type).notify()
                self.assertIn(text, mail.outbox[0].body)
                self.assertIn('7 de octubre', mail.outbox[0].body.lower())

    def test_test_notify_only_sends_to_the_test_recipient(self):
        self.notifier().test_notify()

        self.assertEqual([message.bcc for message in mail.outbox], [[TEST_RECIPIENT]])

    @override_settings(USE_TEST_EMAIL_INSTEAD_FAMILIES_EMAILS=True)
    def test_families_are_not_notified_when_test_email_is_forced(self):
        self.notifier().notify()

        self.assertEqual([message.bcc for message in mail.outbox], [[TEST_RECIPIENT]])

    def test_remittance_without_payment_date_is_not_notified(self):
        self.remittance.payment_date = None

        result = self.notifier().notify()

        self.assertEqual(result.error, AfterSchoolRemittanceNotifier.ERROR_NO_PAYMENT_DATE)
        self.assertEqual(mail.outbox, [])
