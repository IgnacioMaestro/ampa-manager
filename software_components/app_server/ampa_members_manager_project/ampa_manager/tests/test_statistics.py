from django.test import TestCase

from ampa_manager.academic_course.models.level_constants import LevelConstants
from ampa_manager.family.models.membership import Membership
from ampa_manager.statistics.models import Statistic
from ampa_manager.tests.factories import create_active_course, create_family


class TestStatistic(TestCase):
    def test_members_and_children_in_school(self):
        course = create_active_course(2025)
        for surnames, year_of_birth, is_member in (
                ('HH3', 2022, True), ('LH2', 2018, True), ('LH2 no socia', 2018, False), ('Fuera', 2000, True)):
            family = create_family(surnames, year_of_birth=year_of_birth)
            if is_member:
                Membership.objects.create(family=family, academic_course=course)

        self.assertEqual(Statistic.get_level_members_by_total(LevelConstants.ID_LH2), '1/2')
        self.assertEqual(Statistic.get_hh_members_by_total(), '1/1')
        self.assertEqual(Statistic.get_lh_members_by_total(), '1/2')
        self.assertEqual(Statistic.children_in_school(), '3/4')
        self.assertEqual(Statistic.families_in_school(), '3/4')
