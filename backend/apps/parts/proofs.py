import hashlib
import json

from django.shortcuts import get_object_or_404

from apps.claims.models import Claim

from .models import Installation, ProofRecord, SupplierOffer


def digest(snapshot):
    data = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(data).hexdigest()


def file_digest(file):
    value = hashlib.sha256()
    with file.open('rb') as source:
        for chunk in source.chunks():
            value.update(chunk)
    return value.hexdigest()


def snapshot_for(kind, record_id):
    if kind == ProofRecord.INSTALL:
        row = get_object_or_404(Installation.objects.select_related('passport', 'equipment', 'evidence'), pk=record_id)
        offer = SupplierOffer.objects.filter(passport=row.passport, selected=True).first()
        return {
            'kind': kind, 'installation_id': row.id, 'passport_id': row.passport_id,
            'recorded_by_id': row.created_by_id,
            'serial': row.passport.serial, 'mine_id': row.passport.mine_id,
            'supplier_id': row.passport.supplier_id, 'equipment_id': row.equipment_id,
            'equipment_code': row.equipment.code, 'installed_on': row.installed_on.isoformat(),
            'meter_hours': row.meter_hours, 'warranty_hours': offer.warranty_hours if offer else row.passport.warranty_hours,
            'label_photo_sha256': file_digest(row.evidence.file) if row.evidence_id else None,
            'instructions_sha256': file_digest(offer.instructions) if offer else None,
        }
    row = get_object_or_404(Claim.objects.select_related('passport', 'installation', 'evidence'), pk=record_id)
    if kind == ProofRecord.CLAIM:
        return {
            'kind': kind, 'claim_id': row.id, 'installation_id': row.installation_id,
            'recorded_by_id': row.created_by_id,
            'serial': row.passport.serial, 'failed_on': row.failed_on.isoformat(),
            'meter_hours': row.meter_hours, 'description': row.description,
            'assessment': row.assessment, 'photo_sha256': file_digest(row.evidence.file),
        }
    claim_proof = ProofRecord.objects.filter(kind=ProofRecord.CLAIM, record_id=row.id).first()
    return {
        'kind': kind, 'claim_id': row.id, 'serial': row.passport.serial,
        'recorded_by_id': row.decided_by_id,
        'decision': row.status, 'reason': row.decision_reason,
        'decided_at': row.decided_at.isoformat() if row.decided_at else None,
        'claim_sha256': claim_proof.digest if claim_proof else None,
    }


def record_proof(kind, record_id, passport, user):
    snapshot = snapshot_for(kind, record_id)
    return ProofRecord.objects.create(kind=kind, record_id=record_id, passport=passport,
                                      snapshot=snapshot, digest=digest(snapshot), created_by=user)
