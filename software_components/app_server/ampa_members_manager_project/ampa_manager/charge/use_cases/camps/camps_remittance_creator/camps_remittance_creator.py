from typing import Optional

from django.db import transaction
from django.db.models import QuerySet

from ampa_manager.activity.models.camps.camps_edition import CampsEdition
from ampa_manager.activity.models.camps.camps_registration import CampsRegistration
from ampa_manager.activity.models.camps.camps_registration_queryset import CampsRegistrationQuerySet
from ampa_manager.charge.models.camps.camps_receipt import CampsReceipt
from ampa_manager.charge.models.camps.camps_remittance import CampsRemittance
from ampa_manager.charge.use_cases.remittance_creator_error import RemittanceCreatorError


class CampsRemittanceCreator:
    def __init__(self, editions: QuerySet[CampsEdition]):
        self.__editions: QuerySet[CampsEdition] = editions

    @transaction.atomic
    def create(self) -> tuple[Optional[CampsRemittance], Optional[RemittanceCreatorError]]:
        camps_remittance: CampsRemittance = CampsRemittance.objects.create_filled(self.__editions)
        camps_registrations: CampsRegistrationQuerySet = CampsRegistration.objects.of_camps_remittance(
            camps_remittance)
        camps_registration: CampsRegistration
        for camps_registration in camps_registrations.iterator():
            if camps_registration.holder.bank_account.swift_bic is None:
                transaction.set_rollback(True)
                return None, RemittanceCreatorError.BIC_ERROR
            CampsReceipt.objects.create(
                amount=camps_registration.calculate_price(), remittance=camps_remittance,
                camps_registration=camps_registration)
        return camps_remittance, None
