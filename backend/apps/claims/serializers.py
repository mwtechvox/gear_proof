from rest_framework import serializers

from apps.parts.serializers import warranty_info


class ClaimInput(serializers.Serializer):
    passport_id = serializers.IntegerField(min_value=1)
    failed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    description = serializers.CharField()
    photo = serializers.FileField()


class DecisionInput(serializers.Serializer):
    decision = serializers.ChoiceField(choices=['ACCEPTED', 'REJECTED'])
    reason = serializers.CharField()


def claim_info(item):
    return {'id': item.id, 'passport_id': item.passport_id, 'serial': item.passport.serial,
            'part_name': item.passport.part_name, 'mine': item.passport.mine.name,
            'supplier': item.passport.supplier.name, 'failed_on': item.failed_on.isoformat(),
            'meter_hours': item.meter_hours, 'description': item.description, 'evidence_id': item.evidence_id,
            'status': item.status, 'decision_reason': item.decision_reason, 'created_at': item.created_at.isoformat(),
            'decided_at': item.decided_at.isoformat() if item.decided_at else None,
            'warranty': warranty_info(item.passport, item.failed_on, item.meter_hours), 'assessment': item.assessment}
