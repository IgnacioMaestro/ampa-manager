from datetime import date

from django.contrib import admin

from ampa_manager.academic_course.models.active_course import ActiveCourse
from ampa_manager.charge.models.after_school_charge.after_school_receipt import AfterSchoolReceipt
from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.models.camps.camps_receipt import CampsReceipt
from ampa_manager.charge.models.camps.camps_remittance import CampsRemittance
from ampa_manager.charge.models.custody.custody_receipt import CustodyReceipt
from ampa_manager.charge.models.custody.custody_remittance import CustodyRemittance
from ampa_manager.charge.models.fee.fee import Fee
from ampa_manager.charge.models.membership_receipt import MembershipReceipt
from ampa_manager.charge.models.membership_remittance import MembershipRemittance
from ampa_manager.dynamic_settings.dynamic_settings import DynamicSetting
from ampa_manager.family.models.bank_account.bank_bic_code import BankBicCode
from ampa_manager.family.models.membership import Membership
from ampa_manager.tests.admin_test_case import AdminTestCase
from ampa_manager.tests.factories import BIC, create_active_course, create_after_school_edition, \
    create_camps_edition, create_custody_edition, create_family, register_in_after_school, register_in_camps, \
    register_in_custody


class TestAdminPages(AdminTestCase):
    """Every admin page and custom filter loads with at least one instance of each model"""

    @classmethod
    def setUpTestData(cls):
        course = create_active_course()
        family = create_family('García', email='garcia@example.com')
        Membership.objects.create(family=family, academic_course=course)
        Fee.objects.create(academic_course=course, amount=25)
        BankBicCode.objects.create(bank_code='2095', bic_code=BIC)
        DynamicSetting.load()

        payment = {'name': 'Cuota', 'payment_date': date(2025, 10, 7)}
        MembershipReceipt.objects.create(
            remittance=MembershipRemittance.objects.create(course=course, **payment),
            family=family, holder=family.membership_holder)
        after_school_remittance = AfterSchoolRemittance.objects.create(**payment)
        after_school_edition = create_after_school_edition(course)
        after_school_remittance.after_school_editions.add(after_school_edition)
        AfterSchoolReceipt.objects.create(
            amount=10, remittance=after_school_remittance,
            after_school_registration=register_in_after_school(after_school_edition, family))
        custody_remittance = CustodyRemittance.objects.create(**payment)
        custody_edition = create_custody_edition(course)
        custody_remittance.custody_editions.add(custody_edition)
        CustodyReceipt.objects.create(
            amount=10, remittance=custody_remittance, custody_registration=register_in_custody(custody_edition, family))
        camps_remittance = CampsRemittance.objects.create(**payment)
        camps_edition = create_camps_edition(course)
        camps_remittance.camps_editions.add(camps_edition)
        CampsReceipt.objects.create(
            amount=80, remittance=camps_remittance, camps_registration=register_in_camps(camps_edition, family))

    @staticmethod
    def model_admins():
        return [(model, model_admin) for model, model_admin in admin.site._registry.items()
                if model._meta.app_label == ActiveCourse._meta.app_label]

    def assert_loads(self, url: str, data: dict = None):
        self.assertEqual(self.client.get(url, data).status_code, 200)

    def test_list_add_and_change_pages(self):
        for model, _ in self.model_admins():
            with self.subTest(model.__name__):
                self.assert_loads(self.admin_url(model, 'changelist'))
                self.assert_loads(self.admin_url(model, 'add'))
                self.assert_loads(self.admin_url(model, 'change', model.objects.first().pk))

    def test_searches(self):
        for model, model_admin in self.model_admins():
            if model_admin.search_fields:
                with self.subTest(model.__name__):
                    self.assert_loads(self.admin_url(model, 'changelist'), {'q': 'García'})

    def test_custom_filters(self):
        for model, model_admin in self.model_admins():
            for list_filter in model_admin.list_filter:
                if isinstance(list_filter, type) and issubclass(list_filter, admin.SimpleListFilter):
                    for value, _ in list_filter.lookups(None, None, model_admin):
                        with self.subTest(model.__name__, filter=list_filter.__name__, value=value):
                            self.assert_loads(
                                self.admin_url(model, 'changelist'), {list_filter.parameter_name: value})
