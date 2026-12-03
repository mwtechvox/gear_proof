from django.conf import settings
from django.db import models


class Claim(models.Model):
    SUBMITTED = 'SUBMITTED'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'
    STATUS_CHOICES = [(SUBMITTED, 'Илгээсэн'), (ACCEPTED, 'Зөвшөөрсөн'), (REJECTED, 'Татгалзсан')]

    passport = models.ForeignKey('parts.Passport', on_delete=models.PROTECT, related_name='claims')
    installation = models.ForeignKey('parts.Installation', on_delete=models.PROTECT, null=True, blank=True)
    failed_on = models.DateField()
    meter_hours = models.PositiveIntegerField()
    description = models.TextField()
    evidence = models.ForeignKey('parts.EvidenceFile', on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=SUBMITTED)
    assessment = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='created_claims')
    created_at = models.DateTimeField(auto_now_add=True)
    decision_reason = models.TextField(blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='decided_claims')
    decided_at = models.DateTimeField(null=True, blank=True)
