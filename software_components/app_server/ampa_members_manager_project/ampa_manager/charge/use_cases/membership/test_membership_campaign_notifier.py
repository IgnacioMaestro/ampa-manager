from unittest.mock import patch

from django.core import mail
from django.test import TestCase

from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.charge.use_cases.membership.membership_campaign_notifier import MembershipCampaignNotifier
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.factories import ACTIVE_YEAR, create_active_course, create_family
from ampa_manager.tests.mail_settings import TEST_RECIPIENT, use_memory_mail

OUT_OF_SCHOOL_YEAR_OF_BIRTH = 2000


@use_memory_mail
class TestMembershipCampaignNotifier(TestCase):
    @classmethod
    def setUpTestData(cls):
        create_active_course()
        previous_course = AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1)
        for family in (
                create_family('Renueva', email='renueva@example.com'),
                create_family('Fuera', email='fuera@example.com', year_of_birth=OUT_OF_SCHOOL_YEAR_OF_BIRTH),
                create_family('Declina', email='declina@example.com', decline_membership=True),
                create_family('Ambos', email='ambos@example.com', decline_membership=True,
                              year_of_birth=OUT_OF_SCHOOL_YEAR_OF_BIRTH)):
            Membership.objects.create(family=family, academic_course=previous_course)
        create_family('Nueva', email='nueva@example.com')

    def test_each_family_receives_only_the_email_of_its_group(self):
        result = MembershipCampaignNotifier().notify()

        self.assertIsNone(result.error)
        self.assertEqual(
            [sorted(message.bcc) for message in mail.outbox],
            [['renueva@example.com'], ['fuera@example.com'], ['ambos@example.com', 'declina@example.com']])
        self.assertEqual(len({message.body for message in mail.outbox}), 3)

    def test_test_campaign_only_sends_to_the_test_recipient(self):
        MembershipCampaignNotifier(is_a_test=True).notify()

        self.assertEqual([message.bcc for message in mail.outbox], [[TEST_RECIPIENT]] * 3)

    @patch('ampa_manager.utils.mailer.EmailMultiAlternatives.send', side_effect=[Exception('SMTP error'), 1, 1])
    def test_a_failed_group_does_not_stop_the_others(self, send):
        result = MembershipCampaignNotifier().notify()

        self.assertEqual(send.call_count, 3)
        self.assertEqual(result.error, 'SMTP error')
        self.assertEqual(result.error_emails, ['renueva@example.com'])
        self.assertCountEqual(
            result.success_emails, ['fuera@example.com', 'declina@example.com', 'ambos@example.com'])
