from django.test import SimpleTestCase

from ampa_manager.charge.use_cases.membership.mail_notifier_result import MailNotifierResult
from ampa_manager.charge.use_cases.membership.mail_result_merger import MailResultMerger


class TestMailNotifierResult(SimpleTestCase):
    def test_html_is_balanced_and_escapes_external_text(self):
        html = MailNotifierResult(
            success_emails=['ok@example.com'], error_emails=['<b>@example.com'], error='<script>').get_as_html()

        self.assertEqual(html.count('<ul>'), html.count('</ul>'))
        self.assertIn('Sent emails: 1', html)
        self.assertIn('Error emails: 1', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('&lt;b&gt;@example.com', html)
        self.assertNotIn('<script>', html)

    def test_append_ignores_missing_lists(self):
        result = MailNotifierResult()

        result.append_success_emails(None)
        result.append_error_emails(None)

        self.assertEqual((result.success_emails, result.error_emails), ([], []))


class TestMailResultMerger(SimpleTestCase):
    def test_merges_emails_and_errors(self):
        result = MailResultMerger.merge([
            MailNotifierResult(['a'], ['b'], 'Error 1'), MailNotifierResult(['c']), MailNotifierResult([], ['d'], 'Error 2')])

        self.assertEqual(result.success_emails, ['a', 'c'])
        self.assertEqual(result.error_emails, ['b', 'd'])
        self.assertEqual(result.error, 'Error 1. Error 2')

    def test_merge_of_nothing_has_no_error(self):
        result = MailResultMerger.merge([])

        self.assertIsNone(result.error)
        self.assertEqual(result.success_emails, [])
