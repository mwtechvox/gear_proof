from django.db import migrations


def preserve_existing(apps, schema_editor):
    PartDefinition = apps.get_model('parts', 'PartDefinition')
    Passport = apps.get_model('parts', 'Passport')
    Transfer = apps.get_model('parts', 'Transfer')
    Receipt = apps.get_model('parts', 'Receipt')
    Installation = apps.get_model('parts', 'Installation')
    MeterReading = apps.get_model('parts', 'MeterReading')
    Maintenance = apps.get_model('parts', 'Maintenance')
    Claim = apps.get_model('claims', 'Claim')

    for passport in Passport.objects.all():
        definition, _ = PartDefinition.objects.get_or_create(
            supplier_id=passport.supplier_id, name=passport.part_name,
            manufacturer=passport.manufacturer, oem_number='',
            defaults={'warranty_months': passport.warranty_months, 'warranty_hours': passport.warranty_hours},
        )
        passport.definition_id = definition.id
        passport.save(update_fields=['definition'])
        if passport.mine_id:
            receipt = Receipt.objects.filter(passport_id=passport.id).first()
            transfer = Transfer.objects.create(
                passport_id=passport.id, mine_id=passport.mine_id,
                status='ACCEPTED' if receipt else 'OFFERED',
                offered_by_id=passport.created_by_id,
                responded_by_id=receipt.received_by_id if receipt else None,
                responded_at=receipt.received_at if receipt else None,
            )
            Transfer.objects.filter(pk=transfer.pk).update(offered_at=passport.created_at)
            if not receipt:
                passport.mine_id = None
                passport.save(update_fields=['mine'])

    for installation in Installation.objects.all():
        MeterReading.objects.get_or_create(
            equipment_id=installation.equipment_id, passport_id=installation.passport_id,
            recorded_on=installation.installed_on, meter_hours=installation.meter_hours,
            evidence_id=installation.evidence_id,
            defaults={'created_by_id': installation.created_by_id},
        )
        MeterReading.objects.filter(passport_id=installation.passport_id, equipment__isnull=True).update(
            equipment_id=installation.equipment_id,
        )
        for record in Maintenance.objects.filter(passport_id=installation.passport_id):
            record.part_hours = max(0, record.meter_hours - installation.meter_hours)
            record.save(update_fields=['part_hours'])
        for claim in Claim.objects.filter(passport_id=installation.passport_id):
            claim.installation_id = installation.id
            claim.assessment = {
                'hours_used': max(0, claim.meter_hours - installation.meter_hours),
                'pm_status': 'UNKNOWN',
                'legacy': True,
            }
            claim.save(update_fields=['installation', 'assessment'])
            MeterReading.objects.get_or_create(
                equipment_id=installation.equipment_id, passport_id=installation.passport_id,
                recorded_on=claim.failed_on, meter_hours=claim.meter_hours,
                evidence_id=claim.evidence_id,
                defaults={'created_by_id': claim.created_by_id},
            )


class Migration(migrations.Migration):
    dependencies = [
        ('parts', '0002_partdefinition_pmrule_transfer_unitpmrule_and_more'),
        ('claims', '0002_claim_assessment_claim_installation'),
    ]
    operations = [migrations.RunPython(preserve_existing, migrations.RunPython.noop)]
