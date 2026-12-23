from django.db.models.query import QuerySet


class CampsEditionQuerySet(QuerySet):

    def with_remittance(self):
        return self.filter(camps_remittance__isnull=False).distinct()

    def without_remittance(self):
        return self.filter(camps_remittance__isnull=True)
