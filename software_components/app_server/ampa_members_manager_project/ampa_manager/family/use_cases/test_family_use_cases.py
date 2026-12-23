from django.test import TestCase

from ampa_manager.activity.use_cases.importers.import_model_result import ImportModelResult
from ampa_manager.family.models.family import Family
from ampa_manager.family.use_cases.auto_complete_holders import AutoCompleteHolders
from ampa_manager.family.use_cases.family_emails_exporter import FamilyEmailExporter
from ampa_manager.family.use_cases.importers.family_holders_consolidator import FamilyHoldersConsolidator
from ampa_manager.family.use_cases.importers.family_importer import FamilyImporter
from ampa_manager.tests.factories import create_active_course, create_custody_edition, create_family, create_holder, \
    register_in_custody


class TestCompleteHolders(TestCase):
    """AutoCompleteHolders and FamilyHoldersConsolidator complete the missing holders with similar rules"""

    COMPLETERS = (AutoCompleteHolders.complete_holders, lambda family: FamilyHoldersConsolidator(family).consolidate())

    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()

    def setUp(self):
        self.family = create_family('García')
        self.membership_holder = self.family.membership_holder
        self.last_holder = create_holder(self.family.parents.get())

    def holders(self) -> tuple:
        self.family.refresh_from_db()
        return (self.family.membership_holder, self.family.custody_holder,
                self.family.after_school_holder, self.family.camps_holder)

    def clear_holders(self, membership_holder):
        self.family.membership_holder = membership_holder
        self.family.custody_holder = self.family.after_school_holder = self.family.camps_holder = None
        self.family.save()

    def test_missing_holders_use_the_membership_holder(self):
        for complete in self.COMPLETERS:
            with self.subTest(complete):
                self.clear_holders(self.membership_holder)
                complete(self.family)
                self.assertEqual(self.holders(), (self.membership_holder,) * 4)

    def test_last_registration_holder_has_priority(self):
        registration = register_in_custody(create_custody_edition(self.course), self.family)
        registration.holder = self.last_holder
        registration.save()

        for complete in self.COMPLETERS:
            with self.subTest(complete):
                self.clear_holders(self.membership_holder)
                complete(self.family)
                self.assertEqual(self.holders(), (
                    self.membership_holder, self.last_holder, self.membership_holder, self.membership_holder))

    def test_without_any_holder_uses_the_last_created(self):
        for complete in self.COMPLETERS:
            with self.subTest(complete):
                self.clear_holders(None)
                complete(self.family)
                self.assertEqual(self.holders(), (self.last_holder,) * 4)

    def test_family_without_accounts_is_not_completed(self):
        self.family = Family.objects.create(surnames='Sin cuentas')

        for complete in self.COMPLETERS:
            with self.subTest(complete):
                complete(self.family)
                self.assertEqual(self.holders(), (None,) * 4)


class TestFamilyEmailExporter(TestCase):
    def test_exports_unique_emails(self):
        families = [
            create_family('García', email='uno@example.com', secondary_email='dos@example.com'),
            create_family('Ruiz', email='uno@example.com')]
        parent = families[1].parents.get()
        parent.email = 'ana@example.com'
        parent.save()

        self.assertCountEqual(
            FamilyEmailExporter(families).export_to_csv().split(','), ['uno@example.com', 'dos@example.com'])
        self.assertCountEqual(
            FamilyEmailExporter(families, parents_emails=True).export_to_csv().split(','),
            ['uno@example.com', 'dos@example.com', 'ana@example.com'])


class TestFamilyImporter(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.family = create_family('García', email='garcia@example.com')

    def test_new_surnames_are_saved(self):
        result = FamilyImporter('garcia@example.com', 'García López').import_family()

        self.family.refresh_from_db()
        self.assertEqual(result.state, ImportModelResult.UPDATED)
        self.assertEqual(self.family.surnames, 'García López')
        self.assertEqual(self.family.normalized_surnames, 'garcia lopez')

    def test_missing_surnames_do_not_modify_the_family(self):
        result = FamilyImporter('garcia@example.com', None).import_family()

        self.family.refresh_from_db()
        self.assertEqual(result.state, ImportModelResult.NOT_MODIFIED)
        self.assertEqual(self.family.surnames, 'García')

    def test_unknown_email_creates_the_family(self):
        result = FamilyImporter('ruiz@example.com', 'Ruiz').import_family()

        self.assertEqual(result.state, ImportModelResult.CREATED)
        self.assertEqual(Family.objects.get(email='ruiz@example.com').surnames, 'Ruiz')

    def test_errors_do_not_create_families(self):
        for email, surnames in ((None, 'Ruiz'), ('ruiz@example.com', None), ('otro@example.com', 'GARCIA')):
            with self.subTest(email=email, surnames=surnames):
                self.assertEqual(FamilyImporter(email, surnames).import_family().state, ImportModelResult.ERROR)
        self.assertEqual(Family.objects.count(), 1)
