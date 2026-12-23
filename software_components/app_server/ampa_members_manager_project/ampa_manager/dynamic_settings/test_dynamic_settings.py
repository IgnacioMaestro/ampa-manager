from django.core.exceptions import ValidationError
from django.test import TestCase

from ampa_manager.dynamic_settings.dynamic_settings import DynamicSetting


class TestDynamicSetting(TestCase):
    def test_there_is_only_one_and_it_can_not_be_deleted(self):
        DynamicSetting(family_email_domain='@uno.com').save()
        DynamicSetting(family_email_domain='@dos.com').save()
        DynamicSetting.load().delete()

        self.assertEqual(DynamicSetting.objects.get().family_email_domain, '@dos.com')

    def test_load_creates_the_default_settings(self):
        self.assertEqual(DynamicSetting.load().custody_max_days_to_charge_percent, 80)
        self.assertEqual(DynamicSetting.objects.count(), 1)

    def test_domain_is_normalized_and_required(self):
        DynamicSetting(family_email_domain=' Ikastola.com ').save()

        self.assertEqual(DynamicSetting.required_family_email_domain(), '@ikastola.com')
        self.assertTrue(DynamicSetting.family_email_matches_required_domain('Ana@IKASTOLA.com'))
        self.assertFalse(DynamicSetting.family_email_matches_required_domain('ana@otraikastola.com'))

    def test_any_email_matches_without_domain(self):
        self.assertTrue(DynamicSetting.family_email_matches_required_domain('ana@example.com'))

    def test_wrong_domain_is_rejected(self):
        with self.assertRaises(ValidationError):
            DynamicSetting(family_email_domain='ikastola').clean()
