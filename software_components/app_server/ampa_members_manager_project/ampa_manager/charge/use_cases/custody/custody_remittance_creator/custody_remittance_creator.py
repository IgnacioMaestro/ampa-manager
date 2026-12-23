from typing import Optional

from django.db import transaction
from django.db.models import QuerySet

from ampa_manager.activity.models.custody.custody_edition import CustodyEdition
from ampa_manager.activity.models.custody.custody_registration import CustodyRegistration
from ampa_manager.activity.models.custody.custody_registration_queryset import CustodyRegistrationQuerySet
from ...remittance_creator_error import RemittanceCreatorError
from ....models.custody.custody_receipt import CustodyReceipt
from ....models.custody.custody_remittance import CustodyRemittance


class CustodyRemittanceCreator:
    def __init__(self, editions: QuerySet[CustodyEdition]):
        self.__editions: QuerySet[CustodyEdition] = editions

    @transaction.atomic
    def create(self) -> tuple[Optional[CustodyRemittance], Optional[RemittanceCreatorError]]:
        custody_remittance: CustodyRemittance = CustodyRemittance.objects.create_filled(self.__editions)
        custody_registrations: CustodyRegistrationQuerySet = CustodyRegistration.objects.of_custody_remittance(
            custody_remittance)
        custody_registration: CustodyRegistration
        for custody_registration in custody_registrations.iterator():
            if custody_registration.holder.bank_account.swift_bic is None:
                transaction.set_rollback(True)
                return None, RemittanceCreatorError.BIC_ERROR
            CustodyReceipt.objects.create(
                amount=custody_registration.calculate_price(), remittance=custody_remittance,
                custody_registration=custody_registration)
        return custody_remittance, None
