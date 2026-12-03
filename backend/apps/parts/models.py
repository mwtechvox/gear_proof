from django.conf import settings
from django.db import models


class Equipment(models.Model):
    mine = models.ForeignKey('accounts.Organization', on_delete=models.PROTECT)
    code = models.CharField(max_length=80)
    name = models.CharField(max_length=200)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['mine', 'code'], name='equipment_mine_code_unique')]


class PartDefinition(models.Model):
    supplier = models.ForeignKey('accounts.Organization', on_delete=models.PROTECT, related_name='part_definitions')
    name = models.CharField(max_length=200)
    manufacturer = models.CharField(max_length=200)
    oem_number = models.CharField(max_length=100, blank=True)
    expected_life_hours = models.PositiveIntegerField(null=True, blank=True)
    warranty_months = models.PositiveIntegerField(null=True, blank=True)
    warranty_days = models.PositiveIntegerField(null=True, blank=True)
    warranty_hours = models.PositiveIntegerField(null=True, blank=True)


class PMRule(models.Model):
    definition = models.ForeignKey(PartDefinition, on_delete=models.CASCADE, related_name='pm_rules')
    name = models.CharField(max_length=200)
    interval_hours = models.PositiveIntegerField(null=True, blank=True)
    interval_days = models.PositiveIntegerField(null=True, blank=True)
    grace_hours = models.PositiveIntegerField(default=0)
    grace_days = models.PositiveIntegerField(default=0)


class Passport(models.Model):
    supplier = models.ForeignKey('accounts.Organization', on_delete=models.PROTECT, related_name='supplied_passports')
    mine = models.ForeignKey('accounts.Organization', on_delete=models.PROTECT, related_name='received_passports', null=True, blank=True)
    definition = models.ForeignKey(PartDefinition, on_delete=models.PROTECT, related_name='units', null=True, blank=True)
    serial = models.CharField(max_length=100, unique=True)
    part_name = models.CharField(max_length=200)
    manufacturer = models.CharField(max_length=200)
    expected_life_hours = models.PositiveIntegerField(null=True, blank=True)
    warranty_months = models.PositiveIntegerField(null=True, blank=True)
    warranty_days = models.PositiveIntegerField(null=True, blank=True)
    warranty_hours = models.PositiveIntegerField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class UnitPMRule(models.Model):
    passport = models.ForeignKey(Passport, on_delete=models.PROTECT, related_name='pm_rules')
    name = models.CharField(max_length=200)
    interval_hours = models.PositiveIntegerField(null=True, blank=True)
    interval_days = models.PositiveIntegerField(null=True, blank=True)
    grace_hours = models.PositiveIntegerField(default=0)
    grace_days = models.PositiveIntegerField(default=0)


class Transfer(models.Model):
    OFFERED = 'OFFERED'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'
    STATUS_CHOICES = [(OFFERED, 'Илгээсэн'), (ACCEPTED, 'Хүлээн авсан'), (REJECTED, 'Буцаасан')]

    passport = models.ForeignKey(Passport, on_delete=models.PROTECT, related_name='transfers')
    mine = models.ForeignKey('accounts.Organization', on_delete=models.PROTECT)
    status = models.CharField(max_length=8, choices=STATUS_CHOICES, default=OFFERED)
    offered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='offered_transfers')
    offered_at = models.DateTimeField(auto_now_add=True)
    responded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='responded_transfers', null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)


class EvidenceFile(models.Model):
    passport = models.ForeignKey(Passport, on_delete=models.PROTECT, related_name='files', null=True, blank=True)
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name='files', null=True, blank=True)
    kind = models.CharField(max_length=20)
    file = models.FileField(upload_to='evidence/')
    filename = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Receipt(models.Model):
    passport = models.OneToOneField(Passport, on_delete=models.PROTECT, related_name='receipt')
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    received_at = models.DateTimeField(auto_now_add=True)


class Installation(models.Model):
    passport = models.ForeignKey(Passport, on_delete=models.PROTECT, related_name='installations')
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT)
    installed_on = models.DateField()
    meter_hours = models.PositiveIntegerField()
    evidence = models.ForeignKey(EvidenceFile, on_delete=models.PROTECT, null=True, blank=True)
    removed_on = models.DateField(null=True, blank=True)
    removed_meter_hours = models.PositiveIntegerField(null=True, blank=True)
    removal_reason = models.TextField(blank=True)
    removal_evidence = models.ForeignKey(EvidenceFile, on_delete=models.PROTECT, related_name='removals', null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['passport'], condition=models.Q(removed_on__isnull=True), name='one_active_installation_per_part')]


class MeterReading(models.Model):
    passport = models.ForeignKey(Passport, on_delete=models.PROTECT, related_name='readings', null=True, blank=True)
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name='readings', null=True, blank=True)
    recorded_on = models.DateField()
    meter_hours = models.PositiveIntegerField()
    evidence = models.ForeignKey(EvidenceFile, on_delete=models.PROTECT, null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Maintenance(models.Model):
    REPAIR = 'REPAIR'
    INSPECTION = 'INSPECTION'
    KIND_CHOICES = [(REPAIR, 'Засвар'), (INSPECTION, 'Үзлэг')]

    passport = models.ForeignKey(Passport, on_delete=models.PROTECT, related_name='maintenances', null=True, blank=True)
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name='work_entries', null=True, blank=True)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=REPAIR)
    performed_on = models.DateField()
    meter_hours = models.PositiveIntegerField()
    part_hours = models.PositiveIntegerField(null=True, blank=True)
    pm_rule = models.ForeignKey(UnitPMRule, on_delete=models.PROTECT, null=True, blank=True)
    description = models.TextField()
    evidence = models.ForeignKey(EvidenceFile, on_delete=models.PROTECT, null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class PartRequest(models.Model):
    OPEN = 'OPEN'
    CONNECTED = 'CONNECTED'

    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name='part_requests')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=[(OPEN, 'Нээлттэй'), (CONNECTED, 'Холбосон')], default=OPEN)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class SupplierOffer(models.Model):
    request = models.ForeignKey(PartRequest, on_delete=models.PROTECT, related_name='offers')
    supplier = models.ForeignKey('accounts.Organization', on_delete=models.PROTECT)
    passport = models.ForeignKey(Passport, on_delete=models.PROTECT)
    warranty_hours = models.PositiveIntegerField()
    instructions = models.FileField(upload_to='instructions/')
    selected = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['request'], condition=models.Q(selected=True), name='one_selected_offer_per_request')]


class OfferNotification(models.Model):
    OFFER = 'OFFER'
    SELECTED = 'SELECTED'
    CLAIM = 'CLAIM'
    DECISION = 'DECISION'

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    offer = models.ForeignKey(SupplierOffer, on_delete=models.CASCADE, null=True, blank=True)
    claim = models.ForeignKey('claims.Claim', on_delete=models.CASCADE, null=True, blank=True)
    kind = models.CharField(max_length=8, choices=[(OFFER, 'Санал ирсэн'), (SELECTED, 'Санал сонгосон'), (CLAIM, 'Эвдрэл'), (DECISION, 'Шийдвэр')], default=OFFER)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)


class ProofRecord(models.Model):
    INSTALL = 'INSTALL'
    CLAIM = 'CLAIM'
    DECISION = 'DECISION'
    KIND_CHOICES = [(INSTALL, 'Холболт'), (CLAIM, 'Эвдрэл'), (DECISION, 'Шийдвэр')]

    passport = models.ForeignKey(Passport, on_delete=models.PROTECT)
    kind = models.CharField(max_length=8, choices=KIND_CHOICES)
    record_id = models.PositiveBigIntegerField()
    snapshot = models.JSONField()
    digest = models.CharField(max_length=64)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    chain_id = models.PositiveBigIntegerField(null=True, blank=True)
    contract_address = models.CharField(max_length=42, blank=True)
    relayer_address = models.CharField(max_length=42, blank=True)
    tx_hash = models.CharField(max_length=66, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['kind', 'record_id'], name='one_proof_per_event')]
