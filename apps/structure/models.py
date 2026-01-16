from django.db import models

from config.models import MaybeSigarraModel, PhormigaModel, TimestampedModel


class Institution(TimestampedModel, PhormigaModel):
    acronym = models.CharField(max_length=16)
    name = models.CharField(max_length=256)
    
    def __str__(self) -> str:
        return self.acronym.upper()
    class Meta:
        ordering = ['name']

class Department(MaybeSigarraModel):
    name = models.CharField(max_length=256)
    acronym = models.CharField(max_length=16, unique=True)

    institution = models.ForeignKey(
        Institution, related_name="departments", on_delete=models.CASCADE
    )

    def __str__(self) -> str:
        return self.name
    
    class Meta:
        ordering = ['name']
