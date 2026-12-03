from django.conf import settings
from django.db import models


class Organization(models.Model):
    MINE = 'MINE'
    SUPPLIER = 'SUPPLIER'
    KIND_CHOICES = [(MINE, 'Уурхай'), (SUPPLIER, 'Нийлүүлэгч')]

    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=8, choices=KIND_CHOICES)

    def __str__(self):
        return self.name


class Membership(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='membership')
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name='members')
