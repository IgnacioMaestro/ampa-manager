from django.test import TransactionTestCase

from ampa_manager.activity.models.after_school.after_school_edition import AfterSchoolEdition
from ampa_manager.activity.models.camps.camps_edition import CampsEdition
from ampa_manager.activity.models.custody.custody_edition import CustodyEdition
from ampa_manager.charge.models.after_school_charge.after_school_receipt import AfterSchoolReceipt
from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.models.camps.camps_receipt import CampsReceipt
from ampa_manager.charge.models.camps.camps_remittance import CampsRemittance
from ampa_manager.charge.models.custody.custody_receipt import CustodyReceipt
from ampa_manager.charge.models.custody.custody_remittance import CustodyRemittance
from ampa_manager.charge.use_cases.after_school.after_school_remittance_creator.after_school_remittance_creator import \
    AfterSchoolRemittanceCreator
from ampa_manager.charge.use_cases.camps.camps_remittance_creator.camps_remittance_creator import \
    CampsRemittanceCreator
from ampa_manager.charge.use_cases.custody.custody_remittance_creator.custody_remittance_creator import \
    CustodyRemittanceCreator
from ampa_manager.charge.use_cases.remittance_creator_error import RemittanceCreatorError
from ampa_manager.tests.factories import create_active_course, create_after_school_edition, create_camps_edition, \
    create_custody_edition, create_family, register_in_after_school, register_in_camps, register_in_custody


class TestRemittanceCreatorsRollback(TransactionTestCase):
    """Uses real transactions to check that nothing is saved when any bank account has no BIC"""

    def setUp(self):
        self.course = create_active_course()
        self.families = [create_family('Con BIC'), create_family('Sin BIC', bic=None)]

    def assert_nothing_saved(self, result, *models):
        self.assertEqual(result, (None, RemittanceCreatorError.BIC_ERROR))
        for model in models:
            self.assertEqual(model.objects.count(), 0, model.__name__)

    def test_after_school(self):
        edition = create_after_school_edition(self.course)
        for family in self.families:
            register_in_after_school(edition, family)
        creator = AfterSchoolRemittanceCreator(AfterSchoolEdition.objects.all())

        for create in (creator.create_full, creator.create_half, creator.create_left,
                       lambda: creator.create_specific(25.0)):
            self.assert_nothing_saved(create(), AfterSchoolRemittance, AfterSchoolReceipt)

    def test_custody(self):
        edition = create_custody_edition(self.course)
        for family in self.families:
            register_in_custody(edition, family)

        self.assert_nothing_saved(
            CustodyRemittanceCreator(CustodyEdition.objects.all()).create(), CustodyRemittance, CustodyReceipt)

    def test_camps(self):
        edition = create_camps_edition(self.course)
        for family in self.families:
            register_in_camps(edition, family)

        self.assert_nothing_saved(
            CampsRemittanceCreator(CampsEdition.objects.all()).create(), CampsRemittance, CampsReceipt)
