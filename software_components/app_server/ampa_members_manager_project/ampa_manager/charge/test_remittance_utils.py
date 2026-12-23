from datetime import date

from django.test import TestCase
from django.utils import timezone

from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.models.camps.camps_remittance import CampsRemittance
from ampa_manager.charge.models.custody.custody_remittance import CustodyRemittance
from ampa_manager.charge.models.membership_remittance import MembershipRemittance
from ampa_manager.charge.remittance_utils import RemittanceUtils
from ampa_manager.tests.factories import create_active_course


class TestRemittanceUtils(TestCase):
    def test_first_id_of_the_year(self):
        self.assertEqual(RemittanceUtils.get_next_sepa_id(), f'{timezone.now().year}/001')

    def test_counts_all_types_of_remittances_paid_in_the_current_year(self):
        year = timezone.now().year
        this_year = date(year, 6, 1)
        for model in (AfterSchoolRemittance, CampsRemittance, CustodyRemittance):
            model.objects.create(payment_date=this_year)
        MembershipRemittance.objects.create(course=create_active_course(), payment_date=this_year)
        CustodyRemittance.objects.create(payment_date=date(year - 1, 6, 1))

        self.assertEqual(RemittanceUtils.get_next_sepa_id(), f'{year}/005')
