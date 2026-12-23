from django.test import TestCase

from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.activity.models.after_school.after_school_registration import AfterSchoolRegistration
from ampa_manager.activity.models.camps.camps_registration import CampsRegistration
from ampa_manager.activity.models.custody.custody_registration import CustodyRegistration
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.factories import ACTIVE_YEAR, create_active_course, create_after_school_edition, \
    create_camps_edition, create_custody_edition, create_family, register_in_after_school, register_in_camps, \
    register_in_custody


class TestRegistrationQuerySets(TestCase):
    """The three types of registration share the same queries"""

    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.previous_course = AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1)
        cls.member = create_family('Socia')
        cls.no_member = create_family('No socia')
        Membership.objects.create(family=cls.member, academic_course=cls.course)
        Membership.objects.create(family=cls.no_member, academic_course=cls.previous_course)

        cls.registrations = {}
        for model, create_edition, register in (
                (AfterSchoolRegistration, create_after_school_edition, register_in_after_school),
                (CustodyRegistration, create_custody_edition, register_in_custody),
                (CampsRegistration, create_camps_edition, register_in_camps)):
            edition = create_edition(cls.course)
            cls.registrations[model] = (
                register(edition, cls.member),
                register(edition, cls.no_member),
                register(create_edition(cls.previous_course), cls.member))

    def test_queries(self):
        for model, (member, no_member, previous) in self.registrations.items():
            objects = model.objects
            with self.subTest(model.__name__):
                self.assertCountEqual(objects.of_family(self.member), [member, previous])
                self.assertCountEqual(objects.of_child(self.member.child_set.get()), [member, previous])
                self.assertCountEqual(objects.of_active_course(), [member, no_member])
                self.assertCountEqual(objects.of_previous_courses(), [previous])
                self.assertCountEqual(objects.members_in_course(self.course), [member, previous])
                self.assertCountEqual(objects.no_members_in_course(self.course), [no_member])

    def test_price_depends_on_membership(self):
        for model, prices in ((AfterSchoolRegistration, (10, 20)), (CustodyRegistration, (10, 15)),
                              (CampsRegistration, (80, 100))):
            with self.subTest(model.__name__):
                member, no_member, _ = self.registrations[model]
                self.assertEqual((member.calculate_price(), no_member.calculate_price()), prices)
