import io

from django.utils import timezone
from openpyxl import load_workbook

from ampa_manager.family.models.family import Family
from ampa_manager.family.models.holder.holder import Holder
from ampa_manager.family.models.membership import Membership
from ampa_manager.family.models.state import State
from ampa_manager.tests.admin_test_case import AdminTestCase
from ampa_manager.tests.factories import create_active_course, create_family, create_holder


class TestFamilyActions(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.family = create_family('García', email='garcia@example.com')

    def test_complete_holders_counts_each_type(self):
        self.family.camps_holder = self.family.membership_holder
        self.family.save()

        response = self.run_action('complete_holders', self.family)

        message = self.messages_of(response)[0]
        self.assertIn('Titulares de socios: 1 -> 1', message)
        self.assertIn('Titulares de custodia: 0 -> 1', message)
        self.assertIn('Titulares de extraescolares: 0 -> 1', message)
        self.assertIn('Titulares de campamentos: 1 -> 1', message)

    def test_make_and_undo_members(self):
        declined = create_family('Declina', decline_membership=True)

        self.run_action('make_members', self.family, declined)
        self.assertEqual(Membership.objects.get().family, self.family)

        self.run_action('undo_members', self.family, declined)
        self.assertEqual(Membership.objects.count(), 0)

    def test_export_families_to_excel(self):
        response = self.run_action('export_families_xls', self.family)

        rows = list(load_workbook(io.BytesIO(response.content)).active.values)
        self.assertEqual(rows[1], (
            'García', 'No', 'Ana García', None, 'Hijo García', None, None, None, None, 'garcia@example.com', None))

    def test_duplicated_filter(self):
        duplicated = Family.objects.create(surnames='García bis')
        duplicated.parents.add(self.family.parents.get())
        other = create_family('Ruiz')

        for value, expected in (('yes', [self.family, duplicated]), ('no', [other])):
            with self.subTest(value):
                response = self.client.get(self.admin_url(Family, 'changelist'), {'duplicated': value})
                self.assertCountEqual(response.context['cl'].queryset, expected)


class TestHolderAdmin(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        create_active_course()
        cls.holders = [create_holder(), create_holder()]

    def test_authorization_state_actions(self):
        for action, state in (('set_as_sent', State.SENT), ('set_as_signed', State.SIGNED),
                              ('set_as_not_sent', State.NOT_SENT)):
            with self.subTest(action):
                response = self.run_action(action, *self.holders)

                self.assertEqual(Holder.objects.filter(authorization_state=state).count(), 2)
                self.assertIn('2', self.messages_of(response)[0])

    def test_action_message_counts_holders_that_leave_the_filtered_list(self):
        response = self.client.post(
            self.admin_url(Holder, 'changelist') + f'?authorization_state__exact={State.NOT_SENT}',
            {'action': 'set_as_sent', '_selected_action': [self.holders[0].id]}, follow=True)

        self.assertIn('1', self.messages_of(response)[0])

    def test_add_page_proposes_the_next_authorization_number(self):
        year = timezone.now().year
        Holder.objects.filter(id=self.holders[0].id).update(authorization_year=year, authorization_order=41)

        form = self.client.get(self.admin_url(Holder, 'add')).context['adminform'].form

        self.assertEqual(form['authorization_year'].value(), year)
        self.assertEqual(form['authorization_order'].value(), 42)
