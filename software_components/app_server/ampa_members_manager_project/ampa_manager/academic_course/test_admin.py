from ampa_manager.academic_course.models.active_course import ActiveCourse
from ampa_manager.charge.models.fee.fee import Fee
from ampa_manager.charge.models.membership_remittance import MembershipRemittance
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.admin_test_case import AdminTestCase
from ampa_manager.tests.factories import create_active_course, create_family


class TestAcademicCourseAdmin(AdminTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = create_active_course()
        cls.family = create_family('García', year_of_birth=2018)
        Membership.objects.create(family=cls.family, academic_course=cls.course)
        create_family('Ruiz', year_of_birth=2018)

    def test_generate_remittance(self):
        Fee.objects.create(academic_course=self.course, amount=25)

        self.run_action('generate_remittance', self.course)

        remittance = MembershipRemittance.objects.get()
        self.assertEqual(remittance.receipts.get().family, self.family)
        self.assertIsNone(remittance.payment_date)

    def test_generate_remittance_without_fee_shows_an_error(self):
        response = self.run_action('generate_remittance', self.course)

        self.assertEqual(len(self.messages_of(response)), 1)
        self.assertEqual(MembershipRemittance.objects.count(), 0)

    def test_active_course_shows_members_by_level(self):
        response = self.client.get(self.admin_url(ActiveCourse, 'change', 1))

        readonly_values = {
            field.field['name']: field.contents()
            for fieldset in response.context['adminform'] for line in fieldset for field in line if field.is_readonly}
        self.assertEqual(readonly_values['lh2_members'], '1/2')
        self.assertEqual(readonly_values['lh1_members'], '0/0')
        self.assertEqual(readonly_values['hh2_members'], '0/0')
        self.assertEqual(readonly_values['lh_members'], '1/2')
