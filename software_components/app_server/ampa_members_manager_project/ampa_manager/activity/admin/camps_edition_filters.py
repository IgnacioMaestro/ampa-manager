from django.contrib import admin
from django.utils.translation import gettext_lazy as _


class CampsEditionHasRemittanceFilter(admin.SimpleListFilter):
    title = _('Remittance')

    parameter_name = 'remittance'

    def lookups(self, request, model_admin):
        return (
            ('yes', _('Has remittance')),
            ('no', _('No remittance')),
        )

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == 'yes':
                return queryset.with_remittance()
            elif self.value() == 'no':
                return queryset.without_remittance()
        else:
            return queryset
