import uuid

from django.db import models


class BaseModel(models.Model):
    class Meta:
        abstract = True

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)


class TimestampMixin(models.Model):
    class Meta:
        abstract = True

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(null=True, blank=True, default=None)


class PhormigaMixin(models.Model):
    class Meta:
        abstract = True

    phormiga_id = models.UUIDField(unique=True, null=True)


class SigarraMixin(models.Model):
    class Meta:
        abstract = True

    sigarra = models.IntegerField(unique=True, null=True, blank=True)

    def fetch(self):
        raise "Needs to be implemented by subclass"


class TimestampedModel(BaseModel, TimestampMixin):
    class Meta:
        abstract = True


class PhormigaModel(BaseModel, TimestampMixin, PhormigaMixin):
    class Meta:
        abstract = True


class MaybeSigarraModel(BaseModel, TimestampMixin, SigarraMixin, PhormigaMixin):
    class Meta:
        abstract = True



