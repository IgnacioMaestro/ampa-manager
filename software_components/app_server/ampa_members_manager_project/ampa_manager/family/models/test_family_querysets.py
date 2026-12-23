from django.test import TestCase

from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.family.models.child import Child
from ampa_manager.family.models.family import Family
from ampa_manager.family.models.holder.holder import Holder
from ampa_manager.family.models.membership import Membership
from ampa_manager.family.models.parent import Parent
from ampa_manager.tests.factories import ACTIVE_YEAR, create_active_course, create_after_school_edition, \
    create_family, create_holder, register_in_after_school

OUT_OF_SCHOOL_YEAR_OF_BIRTH = 2000


class TestFamilyQuerySetRenewal(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.renew = create_family('Renueva')
        cls.out_of_school = create_family('Fuera', year_of_birth=OUT_OF_SCHOOL_YEAR_OF_BIRTH)
        cls.declined = create_family('Declina', decline_membership=True)
        cls.declined_out_of_school = create_family(
            'Ambos', decline_membership=True, year_of_birth=OUT_OF_SCHOOL_YEAR_OF_BIRTH)
        cls.last_course_families = [cls.renew, cls.out_of_school, cls.declined, cls.declined_out_of_school]
        cls.never_member = create_family('Nunca')

    def create_last_course_memberships(self):
        previous_course = AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1)
        for family in self.last_course_families:
            Membership.objects.create(family=family, academic_course=previous_course)

    def test_every_last_course_member_is_in_exactly_one_group(self):
        self.create_last_course_memberships()
        families = Family.objects

        self.assertCountEqual(families.members_last_course(), self.last_course_families)
        self.assertCountEqual(families.membership_renew(), [self.renew])
        self.assertCountEqual(families.membership_no_renew_no_school_children(), [self.out_of_school])
        self.assertCountEqual(
            families.membership_no_renew_declined(), [self.declined, self.declined_out_of_school])

    def test_groups_are_empty_without_a_previous_course(self):
        families = Family.objects

        for group in (families.members_last_course(), families.membership_renew(),
                      families.membership_no_renew_no_school_children(), families.membership_no_renew_declined()):
            self.assertCountEqual(group, [])

    def test_members_in_course(self):
        Membership.objects.create(family=self.renew, academic_course=self.course)

        self.assertCountEqual(Family.objects.members_in_course(self.course), [self.renew])
        self.assertNotIn(self.renew, Family.objects.no_members_in_course(self.course))
        self.assertIn(self.never_member, Family.objects.no_members_in_course(self.course))


class TestFamilyQuerySet(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.family = create_family('García López', email='uno@example.com', secondary_email='dos@example.com')
        cls.empty = Family.objects.create(surnames='Ruiz', email='')

    def test_holders(self):
        self.assertCountEqual(Family.objects.with_membership_holder(), [self.family])
        self.assertCountEqual(Family.objects.without_membership_holder(), [self.empty])
        self.assertCountEqual(Family.objects.all_holders_completed(), [])

        holder = self.family.membership_holder
        self.family.custody_holder = self.family.camps_holder = self.family.after_school_holder = holder
        self.family.save()

        self.assertCountEqual(Family.objects.all_holders_completed(), [self.family])
        self.assertCountEqual(Family.objects.any_holder_missing(), [self.empty])

    def test_email(self):
        self.assertCountEqual(Family.objects.with_email(), [self.family])
        self.assertCountEqual(Family.objects.without_email(), [self.empty])
        for email in ('uno@example.com', 'dos@example.com'):
            self.assertCountEqual(Family.objects.with_this_email(email), [self.family])

    def test_surnames_ignore_accents_and_case(self):
        self.assertCountEqual(Family.objects.with_these_surnames('GARCIA lopez'), [self.family])

    def test_number_of_parents(self):
        self.assertCountEqual(Family.objects.with_number_of_parents(0), [self.empty])
        self.assertCountEqual(Family.objects.with_number_of_parents(1), [self.family])

        self.family.parents.add(*[Parent.objects.create(name_and_surnames=f'Extra {i}') for i in range(2)])
        self.assertCountEqual(Family.objects.with_more_than_two_parents(), [self.family])

    def test_possible_duplicated_share_a_bank_account(self):
        duplicated = Family.objects.create(surnames='García')
        parent = Parent.objects.create(name_and_surnames='Ana G. López')
        duplicated.parents.add(parent)
        Holder.objects.create(
            parent=parent, bank_account=self.family.membership_holder.bank_account,
            authorization_year=ACTIVE_YEAR, authorization_order=900)

        self.assertCountEqual(Family.objects.possible_duplicated(), [self.family, duplicated])

    def test_after_school_registrations(self):
        for period in ('Lunes', 'Martes'):
            register_in_after_school(create_after_school_edition(self.course, period=period), self.family)

        self.assertCountEqual(
            Family.objects.with_after_school_registrations_in_course(self.course), [self.family])
        self.assertCountEqual(
            Family.objects.without_after_school_registrations_in_course(self.course), [self.empty])


class TestChildParentMembershipAndHolderQuerySets(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.family = create_family('García')
        cls.member = Membership.objects.create(family=cls.family, academic_course=cls.course)
        cls.children = {}
        for name, year_of_birth, repetition in (
                ('HH2', 2023, 0), ('HH5', 2020, 0), ('LH1', 2019, 0), ('LH6', 2014, 0), ('Repite LH6', 2013, 1),
                ('Bebé', 2024, 0), ('DBH', 2013, 0)):
            cls.children[name] = Child.objects.create(
                name=name, year_of_birth=year_of_birth, repetition=repetition, family=create_family_without_child(name))

    def names(self, children) -> set:
        return {child.name for child in children} - {'Hijo García'}

    def test_children_by_cycle(self):
        self.assertEqual(self.names(Child.objects.in_pre_school()), {'HH2', 'HH5'})
        self.assertEqual(self.names(Child.objects.in_primary()), {'LH1', 'LH6', 'Repite LH6'})
        self.assertEqual(self.names(Child.objects.in_school()), {'HH2', 'HH5', 'LH1', 'LH6', 'Repite LH6'})
        self.assertEqual(self.names(Child.objects.out_of_school()), {'Bebé', 'DBH'})

    def test_children_members(self):
        child = self.family.child_set.get()

        self.assertCountEqual(Child.objects.members_in_course(self.course), [child])
        self.assertNotIn(child, Child.objects.no_members_in_course(self.course))
        self.assertCountEqual(Child.objects.in_school_of_family(self.family), [child])

    def test_parents_by_number_of_families(self):
        parent = self.family.parents.get()
        alone = Parent.objects.create(name_and_surnames='Sin familia', email='solo@example.com')
        self.assertCountEqual(Parent.objects.has_no_family(), [alone])
        self.assertCountEqual(Parent.objects.has_one_family(), [parent])
        self.assertCountEqual(Parent.objects.with_email(), [alone])
        self.assertCountEqual(Parent.objects.without_email(), [parent])

        Family.objects.create(surnames='Otra').parents.add(parent)
        self.assertCountEqual(Parent.objects.has_multiple_families(), [parent])

    def test_memberships(self):
        previous_course = AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1)
        Membership.objects.create(family=self.family, academic_course=previous_course)

        self.assertCountEqual(Membership.objects.of_active_course(), [self.member])
        self.assertCountEqual(Membership.objects.of_family(self.family), [self.member])
        self.assertCountEqual(Membership.objects.of_parent(self.family.parents.get()), [self.member])
        self.assertCountEqual(Membership.objects.of_child_with_age(7), [self.member])
        self.assertCountEqual(Membership.objects.of_child_with_age(8), [])

    def test_holders(self):
        holder = self.family.membership_holder
        other = create_holder()

        self.assertCountEqual(Holder.objects.of_family(self.family), [holder])
        self.assertCountEqual(Holder.objects.of_parent(other.parent), [other])
        self.assertCountEqual(Holder.objects.of_bank_account(other.bank_account), [other])
        self.assertEqual(Holder.objects.authorization_with_highest_order(ACTIVE_YEAR), other)
        self.assertEqual(Holder.objects.next_order_for_year(ACTIVE_YEAR), other.authorization_order + 1)
        self.assertEqual(Holder.objects.next_order_for_year(ACTIVE_YEAR + 1), 1)


def create_family_without_child(surnames: str) -> Family:
    return Family.objects.create(surnames=surnames)
