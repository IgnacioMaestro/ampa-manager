import contextlib
import io

from django.test import TestCase
from django.urls import reverse

from ampa_manager.family.models.child import Child
from ampa_manager.family.models.family import Family
from ampa_manager.family.models.parent import Parent
from ampa_manager.tests.factories import create_active_course, create_camps_edition, create_family, create_holder, \
    register_in_camps


class TestValidateData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.family = create_family('García')

    def validations(self) -> dict:
        with contextlib.redirect_stdout(io.StringIO()):
            response = self.client.get(reverse('validate_data'))
        self.assertEqual(response.status_code, 200)
        names = (
            'same_children', 'same_surnames', 'zero_or_many_parents', 'without_holder', 'wrong_holder', 'one_parent',
            'parents_same_email', 'parents_wrong_families', 'children_same_name', 'custody_wrong_holder',
            'camps_wrong_holder', 'after_school_wrong_holder')
        return {name: len(validation.sublists)
                for name, validation in zip(names, response.context['validations'], strict=True)}

    def test_correct_family_only_appears_as_having_one_parent(self):
        self.assertEqual({name for name, count in self.validations().items() if count}, {'one_parent'})

    def test_parent_with_several_families(self):
        Family.objects.create(surnames='Ruiz').parents.add(self.family.parents.get())
        Parent.objects.create(name_and_surnames='Sin familia')

        self.assertEqual(self.validations()['parents_wrong_families'], 2)

    def test_repeated_families_and_children(self):
        repeated = Family.objects.create(surnames='GARCIA')
        Child.objects.create(name='Hijo García', year_of_birth=2018, family=repeated)

        validations = self.validations()

        for name in ('same_children', 'same_surnames', 'children_same_name', 'zero_or_many_parents', 'without_holder'):
            self.assertEqual(validations[name], 1, name)

    def test_holders_of_other_families(self):
        self.family.membership_holder = create_holder()
        register_in_camps(create_camps_edition(self.course), self.family)
        self.family.save()

        validations = self.validations()

        self.assertEqual(validations['wrong_holder'], 1)
        self.assertEqual(validations['camps_wrong_holder'], 1)
