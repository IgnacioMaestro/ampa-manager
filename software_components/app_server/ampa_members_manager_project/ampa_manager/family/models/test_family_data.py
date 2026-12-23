from django.core.exceptions import ValidationError
from django.test import TestCase

from ampa_manager.dynamic_settings.dynamic_settings import DynamicSetting
from ampa_manager.family.models.child import Child
from ampa_manager.family.models.family import Family
from ampa_manager.family.models.parent import Parent
from ampa_manager.tests.factories import create_active_course, create_family, create_holder


class TestFamilyData(TestCase):
    @classmethod
    def setUpTestData(cls):
        create_active_course()
        cls.family = create_family('García López', email='uno@example.com')
        cls.parent = cls.family.parents.get()

    def test_get_emails_does_not_repeat_addresses(self):
        self.parent.email = 'uno@example.com'
        self.parent.save()
        self.family.update_email('dos@example.com')

        self.assertEqual(self.family.get_emails(), ['uno@example.com', 'dos@example.com'])
        self.assertEqual(self.family.get_emails(family_emails=False), ['uno@example.com'])

    def test_update_email_fills_first_the_main_one(self):
        family = Family.objects.create(surnames='Ruiz')

        family.update_email('uno@example.com')
        family.update_email('dos@example.com')

        family.refresh_from_db()
        self.assertEqual((family.email, family.secondary_email), ('uno@example.com', 'dos@example.com'))
        self.assertTrue(family.email_matches('dos@example.com'))
        self.assertFalse(family.email_matches('tres@example.com'))

    def test_update_holders(self):
        holder = create_holder(self.parent)

        self.family.update_membership_holder(holder)
        self.family.update_custody_holder(holder)
        self.family.update_camps_holder(holder)
        self.family.update_after_school_holder(holder)

        self.family.refresh_from_db()
        self.assertEqual(
            {self.family.membership_holder, self.family.custody_holder,
             self.family.camps_holder, self.family.after_school_holder}, {holder})

    def test_clean_rejects_emails_outside_the_required_domain(self):
        DynamicSetting(family_email_domain='@ikastola.com').save()

        with self.assertRaises(ValidationError) as context:
            self.family.clean()

        self.assertEqual(list(context.exception.message_dict), ['email'])

    def test_children_in_school_count(self):
        Child.objects.create(name='Mayor', year_of_birth=2000, family=self.family)

        self.assertEqual(self.family.get_children_count(), 2)
        self.assertEqual(self.family.get_children_in_school_count(), 1)

    def test_similar_and_duplicated_families(self):
        same = Family.objects.create(surnames='GARCIA LOPEZ')
        similar = Family.objects.create(surnames='López Ruiz')
        Family.objects.create(surnames='Gil')

        self.assertCountEqual(self.family.get_similar_names_families(), [same, similar])
        self.assertEqual(Family.get_duplicated_families(), [[self.family, same]])

    def test_duplicated_parents_and_children_in_a_family(self):
        parent = Parent.objects.create(name_and_surnames='ANA GARCIA LOPEZ')
        self.family.parents.add(parent)
        child = Child.objects.create(name='HIJO GARCIA LOPEZ', year_of_birth=2018, family=self.family)

        self.assertCountEqual(Family.get_duplicated_parents()[0], [self.parent, parent])
        self.assertCountEqual(Family.get_duplicated_children()[0], [self.family.child_set.exclude(id=child.id).get(), child])

    def test_family_filtered_by_child(self):
        families = [self.family, create_family('Ruiz')]

        self.assertEqual(Family.get_family_filtered_by_child(families, 'hijo ruiz'), families[1])
        self.assertIsNone(Family.get_family_filtered_by_child(families, 'Otro'))
        self.assertIsNone(Family.get_family_filtered_by_child(families, None))

    def test_review_data(self):
        self.assertEqual(Family.review_data(), [])

        Family.objects.create(surnames='Sin cuenta')

        self.assertEqual(Family.review_data(), ['- Families without bank account: 1'])

    def test_parent_find_and_matches(self):
        self.assertEqual(Parent.find('ana garcia LOPEZ'), self.parent)
        self.assertIsNone(Parent.find('Ana García'))
        self.assertTrue(self.parent.matches_name_and_surnames('Ana Ruiz'))
        self.assertFalse(self.parent.matches_name_and_surnames('Ana Ruiz', strict=True))
        self.assertTrue(self.parent.is_family_email('uno@example.com'))
        self.assertFalse(self.parent.is_family_email('otro@example.com'))

    def test_child_matches(self):
        child = self.family.child_set.get()

        self.assertTrue(child.matches_name('HIJO garcia lopez', strict=True))
        self.assertTrue(child.matches_name('Hijo'))
        self.assertFalse(child.matches_name('Hijo', strict=True))
        self.assertFalse(child.matches_name(None))
