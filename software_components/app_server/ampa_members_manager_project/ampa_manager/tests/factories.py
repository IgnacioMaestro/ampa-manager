import itertools
from typing import Optional

from schwifty import IBAN

from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.academic_course.models.active_course import ActiveCourse
from ampa_manager.activity.models.after_school.after_school import AfterSchool
from ampa_manager.activity.models.after_school.after_school_edition import AfterSchoolEdition
from ampa_manager.activity.models.after_school.after_school_registration import AfterSchoolRegistration
from ampa_manager.activity.models.camps.camps_edition import CampsEdition
from ampa_manager.activity.models.camps.camps_registration import CampsRegistration
from ampa_manager.activity.models.custody.custody_edition import CustodyEdition
from ampa_manager.activity.models.custody.custody_registration import CustodyRegistration
from ampa_manager.activity.models.funding import Funding
from ampa_manager.family.models.bank_account.bank_account import BankAccount
from ampa_manager.family.models.child import Child
from ampa_manager.family.models.family import Family
from ampa_manager.family.models.holder.holder import Holder
from ampa_manager.family.models.parent import Parent

ACTIVE_YEAR = 2025
BIC = 'CAIXESBBXXX'

_numbers = itertools.count(1)


def create_active_course(initial_year: int = ACTIVE_YEAR) -> AcademicCourse:
    course = AcademicCourse.objects.create(initial_year=initial_year)
    ActiveCourse.objects.create(course=course)
    return course


def create_holder(parent: Optional[Parent] = None, bic: Optional[str] = BIC) -> Holder:
    number = next(_numbers)
    if parent is None:
        parent = Parent.objects.create(name_and_surnames=f'Titular {number}')
    iban = str(IBAN.generate('ES', bank_code='2095', account_code=str(number)))
    return Holder.objects.create(
        parent=parent, bank_account=BankAccount.objects.create(iban=iban, swift_bic=bic),
        authorization_year=ACTIVE_YEAR, authorization_order=Holder.objects.next_order_for_year(ACTIVE_YEAR))


def create_family(surnames: str, bic: Optional[str] = BIC, year_of_birth: int = 2018, **fields) -> Family:
    """Family with a parent, a membership holder and a child, by default in LH2"""
    parent = Parent.objects.create(name_and_surnames=f'Ana {surnames}')
    family = Family.objects.create(surnames=surnames, membership_holder=create_holder(parent, bic), **fields)
    family.parents.add(parent)
    Child.objects.create(name=f'Hijo {surnames}', year_of_birth=year_of_birth, family=family)
    return family


def create_after_school_edition(course: AcademicCourse, name: str = 'Ajedrez', **fields) -> AfterSchoolEdition:
    after_school, _ = AfterSchool.objects.get_or_create(name=name, defaults={'funding': Funding.NO_FUNDING})
    defaults = {'period': 'Lunes', 'timetable': '17:00-18:00', 'price_for_member': 10, 'price_for_no_member': 20}
    return AfterSchoolEdition.objects.create(
        after_school=after_school, academic_course=course, **{**defaults, **fields})


def create_custody_edition(course: AcademicCourse, **fields) -> CustodyEdition:
    defaults = {'period': 'Octubre', 'price_for_member': 2, 'price_for_no_member': 3}
    return CustodyEdition.objects.create(academic_course=course, **{**defaults, **fields})


def create_camps_edition(course: AcademicCourse, **fields) -> CampsEdition:
    defaults = {'levels': 'LH1-LH6', 'price_for_member': 80, 'price_for_no_member': 100}
    return CampsEdition.objects.create(academic_course=course, **{**defaults, **fields})


def register_in_after_school(edition: AfterSchoolEdition, family: Family) -> AfterSchoolRegistration:
    return AfterSchoolRegistration.objects.create(
        after_school_edition=edition, child=family.child_set.first(), holder=family.membership_holder)


def register_in_custody(edition: CustodyEdition, family: Family, assisted_days: int = 5) -> CustodyRegistration:
    return CustodyRegistration.objects.create(
        custody_edition=edition, child=family.child_set.first(), holder=family.membership_holder,
        assisted_days=assisted_days)


def register_in_camps(edition: CampsEdition, family: Family) -> CampsRegistration:
    return CampsRegistration.objects.create(
        camps_edition=edition, child=family.child_set.first(), holder=family.membership_holder)
