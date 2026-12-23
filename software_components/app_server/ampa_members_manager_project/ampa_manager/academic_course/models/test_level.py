from django.test import TestCase

from ampa_manager.academic_course.models.level import Level
from ampa_manager.academic_course.models.level_constants import LevelConstants
from ampa_manager.tests.factories import create_active_course


class TestLevel(TestCase):
    def test_level_by_age_at_the_limits(self):
        for age, level in ((1, None), (2, LevelConstants.ID_HH2), (5, LevelConstants.ID_HH5),
                           (6, LevelConstants.ID_LH1), (11, LevelConstants.ID_LH6), (12, None)):
            with self.subTest(age):
                self.assertEqual(Level.get_level_by_age(age), level)

    def test_every_level_has_age_name_and_cycle(self):
        for level in Level.LEVELS_IDS:
            with self.subTest(level):
                self.assertEqual(Level.get_level_by_age(Level.get_age_by_level(level)), level)
                self.assertIsNotNone(Level.get_level_name(level))
                self.assertIsNotNone(Level.get_cycle_by_level(level))
                self.assertEqual(LevelConstants.obtain_level_from_str(level), level)

    def test_cycle_by_level(self):
        self.assertEqual(Level.get_cycle_by_level(LevelConstants.ID_HH5), Level.ID_CYCLE_PRE_SCHOOL)
        self.assertEqual(Level.get_cycle_by_level(LevelConstants.ID_LH1), Level.ID_CYCLE_PRIMARY)
        self.assertIsNone(Level.get_cycle_by_level('DBH1'))

    def test_guess_level(self):
        self.assertEqual(Level.guess_level('LH3A'), LevelConstants.ID_LH3)
        self.assertIsNone(Level.guess_level('DBH1'))

    def test_age_and_repetition_use_the_active_course(self):
        create_active_course(2025)

        self.assertEqual(Level.calculate_age(2018), 7)
        self.assertEqual(Level.calculate_repetition(LevelConstants.ID_LH2, 2018), 0)
        self.assertEqual(Level.calculate_repetition(LevelConstants.ID_LH1, 2018), 1)
        self.assertEqual(Level.calculate_repetition('', 2018), 0)
