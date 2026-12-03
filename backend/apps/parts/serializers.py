import calendar
import hashlib
from datetime import date, timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import Installation, MeterReading


class EquipmentInput(serializers.Serializer):
    code = serializers.CharField(max_length=80)
    name = serializers.CharField(max_length=200)


class DefinitionInput(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    manufacturer = serializers.CharField(max_length=200)
    oem_number = serializers.CharField(max_length=100)
    expected_life_hours = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    warranty_months = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    warranty_days = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    warranty_hours = serializers.IntegerField(min_value=1, required=False, allow_null=True)

    def validate(self, data):
        if not any(data.get(key) for key in ('warranty_months', 'warranty_days', 'warranty_hours')):
            raise serializers.ValidationError('Баталгааны хугацаа эсвэл мото цаг оруулна уу.')
        return data


class PMRuleInput(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    interval_hours = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    interval_days = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    grace_hours = serializers.IntegerField(min_value=0, default=0)
    grace_days = serializers.IntegerField(min_value=0, default=0)

    def validate(self, data):
        if not data.get('interval_hours') and not data.get('interval_days'):
            raise serializers.ValidationError('PM-ийн цаг эсвэл өдрийн давтамж оруулна уу.')
        return data


class PassportInput(serializers.Serializer):
    definition_id = serializers.IntegerField(min_value=1)
    serial = serializers.CharField(max_length=100)
    certificate = serializers.FileField(required=False)


class OfferInput(serializers.Serializer):
    mine_id = serializers.IntegerField(min_value=1)


class TransferInput(serializers.Serializer):
    decision = serializers.ChoiceField(choices=['ACCEPTED', 'REJECTED'])
    serial = serializers.CharField(required=False, allow_blank=True)
    reason = serializers.CharField(required=False, allow_blank=True)


class InstallationInput(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    installed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    photo = serializers.FileField()


class EquipmentPartInput(serializers.Serializer):
    passport_id = serializers.IntegerField(min_value=1)
    installed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    photo = serializers.FileField()


class RemovalInput(serializers.Serializer):
    removed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    reason = serializers.CharField()
    photo = serializers.FileField()


class ReadingInput(serializers.Serializer):
    recorded_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    photo = serializers.FileField()


class MaintenanceInput(serializers.Serializer):
    performed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    description = serializers.CharField()
    pm_rule_id = serializers.IntegerField(min_value=1, required=False)
    document = serializers.FileField()


def file_hash(upload):
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()


def file_info(item):
    return {'id': item.id, 'kind': item.kind, 'filename': item.filename, 'sha256': item.sha256, 'created_at': item.created_at.isoformat()}


def equipment_info(item):
    return {'id': item.id, 'code': item.code, 'name': item.name}


def definition_info(item, detail=False):
    data = {'id': item.id, 'name': item.name, 'manufacturer': item.manufacturer, 'oem_number': item.oem_number,
            'expected_life_hours': item.expected_life_hours, 'warranty_months': item.warranty_months,
            'warranty_days': item.warranty_days, 'warranty_hours': item.warranty_hours}
    if detail:
        data['pm_rules'] = [rule_info(rule) for rule in item.pm_rules.order_by('id')]
    return data


def rule_info(rule):
    return {'id': rule.id, 'name': rule.name, 'interval_hours': rule.interval_hours, 'interval_days': rule.interval_days,
            'grace_hours': rule.grace_hours, 'grace_days': rule.grace_days}


def add_months(day: date, months: int) -> date:
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def equipment_meter(equipment):
    values = [reading.meter_hours for reading in equipment.readings.all()]
    values += [item.meter_hours for item in Installation.objects.filter(equipment=equipment)]
    values += [item.removed_meter_hours for item in Installation.objects.filter(equipment=equipment, removed_meter_hours__isnull=False)]
    return max(values, default=None)


def part_hours(passport, active_meter=None, through=None):
    total = 0
    for installation in passport.installations.order_by('installed_on', 'id'):
        if through and installation.installed_on > through:
            continue
        if installation.removed_meter_hours is not None and (not through or installation.removed_on <= through):
            end = installation.removed_meter_hours
        elif installation.removed_on is None or (through and installation.removed_on > through):
            readings = MeterReading.objects.filter(equipment=installation.equipment, recorded_on__gte=installation.installed_on)
            if through:
                readings = readings.filter(recorded_on__lte=through)
            end = max([item.meter_hours for item in readings] + [installation.meter_hours])
            if active_meter is not None and (installation.removed_on is None or through and installation.removed_on > through):
                end = active_meter
        else:
            end = installation.meter_hours
        total += max(0, end - installation.meter_hours)
    return total


def warranty_info(passport, on, meter_hours=None):
    first = passport.installations.order_by('installed_on', 'id').first()
    if not first:
        return None
    used = part_hours(passport, meter_hours, on)
    dates = []
    if passport.warranty_months:
        dates.append(add_months(first.installed_on, passport.warranty_months))
    if passport.warranty_days:
        dates.append(first.installed_on + timedelta(days=passport.warranty_days))
    expires = min(dates) if dates else None
    return {'hours_used': used, 'hours_remaining': max(0, passport.warranty_hours - used) if passport.warranty_hours else None,
            'expires_on': expires.isoformat() if expires else None,
            'within_terms': (not expires or on < expires) and (not passport.warranty_hours or used < passport.warranty_hours)}


def pm_info(passport, on=None, hours=None):
    on = on or timezone.localdate()
    hours = part_hours(passport) if hours is None else hours
    first = passport.installations.order_by('installed_on', 'id').first()
    if not first:
        return []
    result = []
    for rule in passport.pm_rules.order_by('id'):
        latest = passport.maintenances.filter(pm_rule=rule, performed_on__lte=on).order_by('-performed_on', '-id').first()
        start_date = latest.performed_on if latest else first.installed_on
        start_hours = latest.part_hours if latest and latest.part_hours is not None else 0
        due_date = start_date + timedelta(days=rule.interval_days) if rule.interval_days else None
        due_hours = start_hours + rule.interval_hours if rule.interval_hours else None
        overdue = (due_date is not None and on > due_date + timedelta(days=rule.grace_days)) or (due_hours is not None and hours > due_hours + rule.grace_hours)
        due = (due_date is not None and on >= due_date) or (due_hours is not None and hours >= due_hours)
        result.append({**rule_info(rule), 'due_on': due_date.isoformat() if due_date else None, 'due_hours': due_hours,
                       'status': 'OVERDUE' if overdue else 'DUE' if due else 'OK'})
    return result


def passport_info(item, detail=False):
    active = item.installations.filter(removed_on__isnull=True).select_related('equipment').first()
    latest_transfer = item.transfers.order_by('-id').first()
    status = 'INSTALLED' if active else 'REMOVED' if item.installations.exists() else 'RECEIVED' if item.mine_id else 'OFFERED' if latest_transfer and latest_transfer.status == 'OFFERED' else 'STOCK'
    data = {'id': item.id, 'serial': item.serial, 'part_name': item.part_name, 'manufacturer': item.manufacturer,
            'oem_number': item.definition.oem_number if item.definition_id else '', 'definition_id': item.definition_id,
            'supplier': item.supplier.name, 'mine': item.mine.name if item.mine_id else None,
            'expected_life_hours': item.expected_life_hours, 'warranty_months': item.warranty_months,
            'warranty_days': item.warranty_days, 'warranty_hours': item.warranty_hours,
            'status': status, 'created_at': item.created_at.isoformat(),
            'equipment_code': active.equipment.code if active else None,
            'pm_rules': pm_info(item),
            'transfer': {'id': latest_transfer.id, 'mine': latest_transfer.mine.name, 'status': latest_transfer.status,
                         'rejection_reason': latest_transfer.rejection_reason} if latest_transfer else None}
    if not detail:
        return data
    data['installation'] = {'id': active.id, 'installed_on': active.installed_on.isoformat(), 'meter_hours': active.meter_hours,
                            'equipment': equipment_info(active.equipment), 'evidence_id': active.evidence_id} if active else None
    data['installations'] = [{'id': row.id, 'installed_on': row.installed_on.isoformat(), 'meter_hours': row.meter_hours,
                              'equipment': equipment_info(row.equipment), 'removed_on': row.removed_on.isoformat() if row.removed_on else None,
                              'removed_meter_hours': row.removed_meter_hours, 'removal_reason': row.removal_reason}
                             for row in item.installations.select_related('equipment').order_by('installed_on', 'id')]
    equipment_ids = item.installations.values_list('equipment_id', flat=True)
    data['readings'] = [{'id': row.id, 'recorded_on': row.recorded_on.isoformat(), 'meter_hours': row.meter_hours,
                         'equipment': equipment_info(row.equipment), 'evidence_id': row.evidence_id}
                        for row in MeterReading.objects.filter(equipment_id__in=equipment_ids).select_related('equipment').order_by('recorded_on', 'id')
                        if item.mine_id and row.equipment.mine_id == item.mine_id and any(
                            episode.equipment_id == row.equipment_id and episode.installed_on <= row.recorded_on
                            and (episode.removed_on is None or row.recorded_on <= episode.removed_on)
                            for episode in item.installations.all())]
    data['maintenances'] = [{'id': row.id, 'performed_on': row.performed_on.isoformat(), 'meter_hours': row.meter_hours,
                             'part_hours': row.part_hours, 'pm_rule_id': row.pm_rule_id, 'description': row.description, 'evidence_id': row.evidence_id}
                            for row in item.maintenances.order_by('performed_on', 'id')]
    data['files'] = [file_info(file) for file in item.files.order_by('created_at', 'id')]
    data['warranty'] = warranty_info(item, timezone.localdate())
    return data
