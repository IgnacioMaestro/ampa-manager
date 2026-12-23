from django.core import mail
from django.test import SimpleTestCase, override_settings

from ampa_manager.charge.use_cases.membership.mail_notifier_result import MailNotifierResult
from ampa_manager.utils.mailer import Mailer


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    EMAIL_HOST='localhost', EMAIL_HOST_USER='user', EMAIL_HOST_PASSWORD='pass',
    TEST_EMAIL_RECIPIENT='test@example.com')
class TestMailer(SimpleTestCase):
    FAMILY_EMAILS = ['family1@example.com', 'family2@example.com']

    @staticmethod
    def send(recipients: list[str]) -> MailNotifierResult:
        return Mailer.send_template_mail(
            subject='Subject', body_html_template='emails/membership_remittance_email.html',
            body_html_context={}, bcc_recipients=recipients, body_text_content='Text')

    @override_settings(USE_TEST_EMAIL_INSTEAD_FAMILIES_EMAILS=True)
    def test_sends_only_to_test_recipient_when_enabled(self):
        result = self.send(self.FAMILY_EMAILS)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].recipients(), ['test@example.com'])
        self.assertEqual(result.success_emails, ['test@example.com'])
        self.assertIsNone(result.error)

    @override_settings(USE_TEST_EMAIL_INSTEAD_FAMILIES_EMAILS=False)
    def test_sends_to_families_when_disabled(self):
        result = self.send(self.FAMILY_EMAILS)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].recipients(), self.FAMILY_EMAILS)
        self.assertEqual(result.success_emails, self.FAMILY_EMAILS)

    @override_settings(USE_TEST_EMAIL_INSTEAD_FAMILIES_EMAILS=True)
    def test_does_not_send_without_recipients_when_enabled(self):
        self.send([])

        self.assertEqual(len(mail.outbox), 0)
