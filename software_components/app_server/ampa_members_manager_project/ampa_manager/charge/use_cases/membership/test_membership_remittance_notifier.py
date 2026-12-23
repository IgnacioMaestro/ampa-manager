from datetime import date

from django.core import mail
from django.test import TestCase

from ampa_manager.charge.models.fee.fee import Fee
from ampa_manager.charge.models.membership_receipt import MembershipReceipt
from ampa_manager.charge.models.membership_remittance import MembershipRemittance
from ampa_manager.charge.use_cases.membership.membership_remittance_notifier import MembershipRemittanceNotifier
from ampa_manager.tests.factories import create_active_course, create_family
from ampa_manager.tests.mail_settings import TEST_RECIPIENT, use_memory_mail


@use_memory_mail
class TestMembershipRemittanceNotifier(TestCase):
    @classmethod
    def setUpTestData(cls):
        course = create_active_course()
        Fee.objects.create(academic_course=course, amount=25)
        cls.remittance = MembershipRemittance.objects.create(course=course, payment_date=date(2025, 10, 7))
        for surnames, emails in (
                ('García', {'email': 'garcia@example.com', 'secondary_email': 'compartido@example.com'}),
                ('Ruiz', {'email': 'compartido@example.com'}),
                ('Gil', {})):
            family = create_family(surnames, **emails)
            MembershipReceipt.objects.create(
                remittance=cls.remittance, family=family, holder=family.membership_holder)

    def test_sends_one_email_with_amount_and_date_without_repeating_addresses(self):
        result = MembershipRemittanceNotifier(self.remittance).notify()

        self.assertIsNone(result.error)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].bcc, ['garcia@example.com', 'compartido@example.com'])
        self.assertIn('25 €', mail.outbox[0].body)
        self.assertIn('7 de octubre', mail.outbox[0].body.lower())

    def test_test_notify_only_sends_to_the_test_recipient(self):
        MembershipRemittanceNotifier(self.remittance).test_notify()

        self.assertEqual([message.bcc for message in mail.outbox], [[TEST_RECIPIENT]])

    def test_remittance_without_payment_date_is_not_notified(self):
        self.remittance.payment_date = None

        result = MembershipRemittanceNotifier(self.remittance).notify()

        self.assertEqual(result.error, MembershipRemittanceNotifier.ERROR_NO_PAYMENT_DATE)
        self.assertEqual(mail.outbox, [])
