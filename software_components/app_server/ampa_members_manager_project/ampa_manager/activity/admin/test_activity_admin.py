from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.activity.models.after_school.after_school_registration import AfterSchoolRegistration
from ampa_manager.activity.models.camps.camps_edition import CampsEdition
from ampa_manager.activity.models.camps.camps_registration import CampsRegistration
from ampa_manager.activity.models.custody.custody_edition import CustodyEdition
from ampa_manager.activity.models.custody.custody_registration import CustodyRegistration
from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.models.camps.camps_remittance import CampsRemittance
from ampa_manager.charge.models.custody.custody_remittance import CustodyRemittance
from ampa_manager.tests.admin_test_case import AdminTestCase
from ampa_manager.tests.factories import ACTIVE_YEAR, create_active_course, create_after_school_edition, \
    create_camps_edition, create_custody_edition, create_family, register_in_after_school, register_in_camps, \
    register_in_custody


class TestRegistrationAdmin(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        course = create_active_course()
        cls.family = create_family('García')
        cls.other_family = create_family('Ruiz')
        cls.edition_data = {
            AfterSchoolRegistration: {'after_school_edition': create_after_school_edition(course).id},
            CustodyRegistration: {'custody_edition': create_custody_edition(course).id, 'assisted_days': 5},
            CampsRegistration: {'camps_edition': create_camps_edition(course).id},
        }

    def add(self, model, **data):
        return self.client.post(self.admin_url(model, 'add'), {**self.edition_data[model], **data})

    def test_add_page_loads(self):
        for model in self.edition_data:
            with self.subTest(model.__name__):
                self.assertEqual(self.client.get(self.admin_url(model, 'add')).status_code, 200)

    def test_missing_child_or_holder_shows_a_form_error(self):
        for model in self.edition_data:
            for data, missing in (
                    ({'holder': self.family.membership_holder_id}, 'child'),
                    ({'child': self.family.child_set.get().id}, 'holder')):
                with self.subTest(model.__name__, missing=missing):
                    response = self.add(model, **data)

                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(list(response.context['adminform'].form.errors), [missing])

    def test_holder_of_other_family_is_rejected(self):
        for model in self.edition_data:
            with self.subTest(model.__name__):
                response = self.add(
                    model, child=self.family.child_set.get().id, holder=self.other_family.membership_holder_id)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(model.objects.count(), 0)

    def test_registration_is_saved(self):
        for model in self.edition_data:
            with self.subTest(model.__name__):
                response = self.add(
                    model, child=self.family.child_set.get().id, holder=self.family.membership_holder_id)

                self.assertEqual(response.status_code, 302)
                self.assertEqual(model.objects.get().holder, self.family.membership_holder)


class TestEditionAdmin(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.previous_course = AcademicCourse.objects.create(initial_year=ACTIVE_YEAR - 1)

    def filtered(self, model, **filters):
        return list(self.client.get(self.admin_url(model, 'changelist'), filters).context['cl'].queryset)

    def test_remittance_filter(self):
        for model, create_edition, remittance_model, relation in (
                (CampsEdition, create_camps_edition, CampsRemittance, 'camps_editions'),
                (CustodyEdition, create_custody_edition, CustodyRemittance, 'custody_editions')):
            with self.subTest(model.__name__):
                charged = create_edition(self.course)
                not_charged = create_edition(self.previous_course)
                for _ in range(2):
                    getattr(remittance_model.objects.create(), relation).add(charged)

                self.assertEqual(self.filtered(model, remittance='yes'), [charged])
                self.assertEqual(self.filtered(model, remittance='no'), [not_charged])

    def test_custody_course_filter_is_combined_with_other_filters(self):
        october = create_custody_edition(self.course)
        create_custody_edition(self.course, period='Noviembre')
        previous = create_custody_edition(self.previous_course)

        self.assertEqual(self.filtered(CustodyEdition, course='current', period='Octubre'), [october])
        self.assertEqual(self.filtered(CustodyEdition, course='previous', period='Octubre'), [previous])

    def test_calculate_prices_without_cost_shows_a_message(self):
        edition = create_custody_edition(self.course, cost=None)
        register_in_custody(edition, create_family('García'))

        response = self.run_action('calculate_prices', edition)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.messages_of(response)), 1)
        edition.refresh_from_db()
        self.assertEqual(edition.price_for_member, 2)

    def test_calculate_prices(self):
        edition = create_custody_edition(self.course, cost=100, days_with_service=20)
        register_in_custody(edition, create_family('García'), assisted_days=10)

        response = self.run_action('calculate_prices', edition)

        edition.refresh_from_db()
        self.assertGreaterEqual(edition.charged, 100)
        self.assertIn(str(edition.price_for_no_member), self.messages_of(response)[0])

    def test_create_remittance_actions(self):
        for create_edition, register, remittance_model, action in (
                (create_after_school_edition, register_in_after_school, AfterSchoolRemittance,
                 'create_after_school_remittance'),
                (create_custody_edition, register_in_custody, CustodyRemittance, 'create_custody_remittance'),
                (create_camps_edition, register_in_camps, CampsRemittance, 'create_camps_remittance')):
            with self.subTest(action):
                edition = create_edition(self.course)
                register(edition, create_family(f'Con {action}'))
                self.run_action(action, edition)
                self.assertEqual(remittance_model.objects.get().receipts.count(), 1)

                register(edition, create_family(f'Sin {action}', bic=None))
                response = self.run_action(action, edition)
                self.assertIn('bic=without', self.messages_of(response)[0])
                self.assertEqual(remittance_model.objects.count(), 1)

    def test_download_families_emails(self):
        edition = create_after_school_edition(self.course)
        register_in_after_school(edition, create_family('García', email='garcia@example.com'))

        response = self.run_action('download_families_emails', edition)

        self.assertEqual(response.content.decode(), 'garcia@example.com')
