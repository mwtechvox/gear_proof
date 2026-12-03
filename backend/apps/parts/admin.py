from django.contrib import admin

from .models import (Equipment, EvidenceFile, Installation, Maintenance, MeterReading, PartDefinition,
                     OfferNotification, PartRequest, Passport, PMRule, Receipt, SupplierOffer, Transfer, UnitPMRule)

for model in (Equipment, PartDefinition, Passport, PartRequest, SupplierOffer, OfferNotification, PMRule, UnitPMRule, Transfer, EvidenceFile, Receipt, Installation, MeterReading, Maintenance):
    admin.site.register(model)
