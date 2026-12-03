from django.db import models, transaction
from django.http import FileResponse
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Organization
from apps.accounts.permissions import member

from .models import Equipment, EvidenceFile, Installation, Maintenance, MeterReading, PartDefinition, Passport, PMRule, Receipt, Transfer, UnitPMRule
from .serializers import (DefinitionInput, EquipmentInput, EquipmentPartInput, InstallationInput, MaintenanceInput, OfferInput, PassportInput,
                          PMRuleInput, ReadingInput, RemovalInput, TransferInput, definition_info, equipment_info,
                          equipment_meter, file_hash, part_hours, passport_info, rule_info)


def visible_passport(request, pk):
    org = member(request)
    return get_object_or_404(Passport.objects.select_related('supplier', 'mine', 'definition'), pk=pk,
                             **({'mine': org} if org.kind == Organization.MINE else {'supplier': org}))


def save_file(passport, kind, upload, user, equipment=None):
    return EvidenceFile.objects.create(passport=passport, equipment=equipment, kind=kind, file=upload,
                                       filename=upload.name, sha256=file_hash(upload), uploaded_by=user)


def active_passport(request, pk):
    passport = get_object_or_404(Passport, pk=pk, mine=member(request, Organization.MINE))
    return passport, passport.installations.filter(removed_on__isnull=True).select_related('equipment').first()


class MineList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        member(request, Organization.SUPPLIER)
        return Response([{'id': org.id, 'name': org.name} for org in Organization.objects.filter(kind=Organization.MINE).order_by('name')])


class EquipmentList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = member(request, Organization.MINE)
        return Response([{**equipment_info(item), 'meter_hours': equipment_meter(item)} for item in Equipment.objects.filter(mine=org).order_by('code')])

    def post(self, request):
        org = member(request, Organization.MINE)
        form = EquipmentInput(data=request.data)
        form.is_valid(raise_exception=True)
        if Equipment.objects.filter(mine=org, code=form.validated_data['code']).exists():
            return Response({'detail': 'Энэ техникийн код бүртгэлтэй байна.'}, status=400)
        return Response(equipment_info(Equipment.objects.create(mine=org, **form.validated_data)), status=201)


class EquipmentReadings(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, pk):
        equipment = get_object_or_404(Equipment, pk=pk, mine=member(request, Organization.MINE))
        return Response([{'id': row.id, 'recorded_on': row.recorded_on.isoformat(), 'meter_hours': row.meter_hours,
                          'evidence_id': row.evidence_id} for row in equipment.readings.order_by('-recorded_on', '-id')])

    @transaction.atomic
    def post(self, request, pk):
        equipment = get_object_or_404(Equipment, pk=pk, mine=member(request, Organization.MINE))
        form = ReadingInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        latest = equipment.readings.order_by('-recorded_on', '-id').first()
        if data['recorded_on'] > timezone.localdate() or (latest and (data['recorded_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': 'Огноо эсвэл мото цаг өмнөх бүртгэлтэй таарахгүй байна.'}, status=400)
        evidence = save_file(None, 'METER', data['photo'], request.user, equipment)
        row = MeterReading.objects.create(equipment=equipment, recorded_on=data['recorded_on'], meter_hours=data['meter_hours'],
                                          evidence=evidence, created_by=request.user)
        return Response({'id': row.id}, status=201)


class MarketplaceList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mine = member(request, Organization.MINE)
        items = Passport.objects.filter(models.Q(mine__isnull=True) | models.Q(mine=mine), definition__isnull=False).select_related('supplier', 'definition').order_by('-created_at')
        return Response([{
            'id': item.id, 'serial': item.serial, 'part_name': item.part_name,
            'manufacturer': item.manufacturer, 'supplier': item.supplier.name,
            'oem_number': item.definition.oem_number if item.definition_id else '',
            'expected_life_hours': item.expected_life_hours,
            'warranty_months': item.warranty_months, 'warranty_days': item.warranty_days,
            'warranty_hours': item.warranty_hours,
            'pm_rules': [rule_info(rule) for rule in (item.pm_rules.all() if item.mine_id else item.definition.pm_rules.all())],
            'source': 'MINE' if item.mine_id else 'SUPPLIER',
        } for item in items if not item.installations.filter(removed_on__isnull=True).exists()
          and (item.mine_id or not item.transfers.filter(status=Transfer.OFFERED).exists())])


class EquipmentParts(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        mine = member(request, Organization.MINE)
        equipment = get_object_or_404(Equipment, pk=pk, mine=mine)
        form = EquipmentPartInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        passport = get_object_or_404(Passport.objects.select_for_update().select_related('definition').filter(
            models.Q(mine=mine) | models.Q(mine__isnull=True), definition__isnull=False), pk=data['passport_id'])
        if passport.installations.filter(removed_on__isnull=True).exists() or (not passport.mine_id and passport.transfers.filter(status=Transfer.OFFERED).exists()):
            return Response({'detail': 'Энэ сэлбэг одоо холбох боломжгүй байна.'}, status=400)
        latest = equipment.readings.order_by('-recorded_on', '-id').first()
        previous = passport.installations.order_by('-installed_on', '-id').first()
        if data['installed_on'] > timezone.localdate() or (previous and data['installed_on'] < previous.removed_on) or (latest and (data['installed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': f'Техникийн сүүлийн бүртгэл {latest.recorded_on} · {latest.meter_hours} цаг. Үүнээс хойших огноо, багагүй мотоцаг оруулна уу.' if latest else 'Суурилуулсан өдөр өнөөдрөөс хойш байж болохгүй.'}, status=400)
        if passport.mine_id is None:
            definition = passport.definition
            passport.mine = mine
            passport.part_name = definition.name
            passport.manufacturer = definition.manufacturer
            passport.expected_life_hours = definition.expected_life_hours
            passport.warranty_months = definition.warranty_months
            passport.warranty_days = definition.warranty_days
            passport.warranty_hours = definition.warranty_hours
            passport.save(update_fields=['mine', 'part_name', 'manufacturer', 'expected_life_hours', 'warranty_months', 'warranty_days', 'warranty_hours'])
            for rule in definition.pm_rules.all():
                UnitPMRule.objects.create(passport=passport, name=rule.name, interval_hours=rule.interval_hours,
                                          interval_days=rule.interval_days, grace_hours=rule.grace_hours, grace_days=rule.grace_days)
            Transfer.objects.create(passport=passport, mine=mine, status=Transfer.ACCEPTED,
                                    offered_by=passport.created_by, responded_by=request.user, responded_at=timezone.now())
            Receipt.objects.create(passport=passport, received_by=request.user)
        evidence = save_file(passport, 'INSTALLATION', data['photo'], request.user, equipment)
        Installation.objects.create(passport=passport, equipment=equipment, installed_on=data['installed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        MeterReading.objects.create(passport=passport, equipment=equipment, recorded_on=data['installed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        return Response(passport_info(passport, True), status=201)


class DefinitionList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = member(request, Organization.SUPPLIER)
        return Response([definition_info(item, True) for item in PartDefinition.objects.filter(supplier=org).order_by('-id')])

    def post(self, request):
        org = member(request, Organization.SUPPLIER)
        form = DefinitionInput(data=request.data)
        form.is_valid(raise_exception=True)
        item = PartDefinition.objects.create(supplier=org, **form.validated_data)
        return Response(definition_info(item, True), status=201)


class DefinitionRuleList(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        definition = get_object_or_404(PartDefinition, pk=pk, supplier=member(request, Organization.SUPPLIER))
        form = PMRuleInput(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(rule_info(PMRule.objects.create(definition=definition, **form.validated_data)), status=201)


class PassportList(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        org = member(request)
        items = Passport.objects.filter(**({'mine': org} if org.kind == Organization.MINE else {'supplier': org})).select_related('mine', 'supplier', 'definition').order_by('-created_at')
        return Response([passport_info(item) for item in items])

    @transaction.atomic
    def post(self, request):
        supplier = member(request, Organization.SUPPLIER)
        form = PassportInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        definition = get_object_or_404(PartDefinition, pk=data['definition_id'], supplier=supplier)
        if not definition.oem_number:
            return Response({'detail': 'OEM дугаартай сэлбэгийн төрөл сонгоно уу.'}, status=400)
        if Passport.objects.filter(serial=data['serial']).exists():
            return Response({'detail': 'Энэ серийн дугаар бүртгэлтэй байна.'}, status=400)
        passport = Passport.objects.create(supplier=supplier, definition=definition, serial=data['serial'],
                                            part_name=definition.name, manufacturer=definition.manufacturer,
                                            expected_life_hours=definition.expected_life_hours,
                                            warranty_months=definition.warranty_months, warranty_days=definition.warranty_days,
                                            warranty_hours=definition.warranty_hours, created_by=request.user)
        if data.get('certificate'):
            save_file(passport, 'CERTIFICATE', data['certificate'], request.user)
        return Response(passport_info(passport, True), status=201)


class PassportDetail(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return Response(passport_info(visible_passport(request, pk), True))


class OfferPassport(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        passport = get_object_or_404(Passport, pk=pk, supplier=member(request, Organization.SUPPLIER), mine__isnull=True)
        if passport.transfers.filter(status=Transfer.OFFERED).exists():
            return Response({'detail': 'Шилжүүлгийн хариу хүлээж байна.'}, status=400)
        form = OfferInput(data=request.data)
        form.is_valid(raise_exception=True)
        mine = get_object_or_404(Organization, pk=form.validated_data['mine_id'], kind=Organization.MINE)
        definition = passport.definition
        passport.part_name = definition.name
        passport.manufacturer = definition.manufacturer
        passport.expected_life_hours = definition.expected_life_hours
        passport.warranty_months = definition.warranty_months
        passport.warranty_days = definition.warranty_days
        passport.warranty_hours = definition.warranty_hours
        passport.save(update_fields=['part_name', 'manufacturer', 'expected_life_hours', 'warranty_months', 'warranty_days', 'warranty_hours'])
        for rule in definition.pm_rules.all():
            UnitPMRule.objects.create(passport=passport, name=rule.name, interval_hours=rule.interval_hours,
                                      interval_days=rule.interval_days, grace_hours=rule.grace_hours, grace_days=rule.grace_days)
        transfer = Transfer.objects.create(passport=passport, mine=mine, offered_by=request.user)
        return Response({'id': transfer.id, 'status': transfer.status}, status=201)


class TransferList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = member(request, Organization.MINE)
        return Response([{'id': row.id, 'passport_id': row.passport_id, 'serial': row.passport.serial,
                          'part_name': row.passport.part_name, 'supplier': row.passport.supplier.name,
                          'oem_number': row.passport.definition.oem_number if row.passport.definition_id else '',
                          'warranty_months': row.passport.warranty_months, 'warranty_days': row.passport.warranty_days,
                          'warranty_hours': row.passport.warranty_hours,
                          'pm_rules': [rule_info(rule) for rule in row.passport.pm_rules.all()],
                          'status': row.status, 'rejection_reason': row.rejection_reason}
                         for row in Transfer.objects.filter(mine=org).select_related('passport__supplier').order_by('-id')])


class TransferDecision(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        transfer = get_object_or_404(Transfer.objects.select_for_update().select_related('passport'), pk=pk,
                                     mine=member(request, Organization.MINE), status=Transfer.OFFERED)
        form = TransferInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        if data['decision'] == Transfer.ACCEPTED and data.get('serial') != transfer.passport.serial:
            return Response({'detail': 'Серийн дугаар таарахгүй байна.'}, status=400)
        if data['decision'] == Transfer.REJECTED and not data.get('reason'):
            return Response({'detail': 'Буцаасан шалтгаан оруулна уу.'}, status=400)
        transfer.status = data['decision']
        transfer.rejection_reason = data.get('reason', '')
        transfer.responded_by = request.user
        transfer.responded_at = timezone.now()
        transfer.save(update_fields=['status', 'rejection_reason', 'responded_by', 'responded_at'])
        if transfer.status == Transfer.ACCEPTED:
            transfer.passport.mine = transfer.mine
            transfer.passport.save(update_fields=['mine'])
            Receipt.objects.create(passport=transfer.passport, received_by=request.user)
        else:
            transfer.passport.pm_rules.all().delete()
        return Response({'id': transfer.id, 'status': transfer.status})


class InstallPassport(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        passport = get_object_or_404(Passport, pk=pk, mine=member(request, Organization.MINE))
        if passport.installations.filter(removed_on__isnull=True).exists():
            return Response({'detail': 'Сэлбэг аль хэдийн суурилуулсан байна.'}, status=400)
        form = InstallationInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        equipment = get_object_or_404(Equipment, pk=data['equipment_id'], mine=passport.mine)
        latest = equipment.readings.order_by('-recorded_on', '-id').first()
        previous = passport.installations.order_by('-removed_on', '-id').first()
        if data['installed_on'] > timezone.localdate() or (previous and data['installed_on'] < previous.removed_on) or (latest and (data['installed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': 'Огноо эсвэл мото цаг өмнөх бүртгэлтэй таарахгүй байна.'}, status=400)
        evidence = save_file(passport, 'INSTALLATION', data['photo'], request.user, equipment)
        Installation.objects.create(passport=passport, equipment=equipment, installed_on=data['installed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        MeterReading.objects.create(passport=passport, equipment=equipment, recorded_on=data['installed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        return Response(passport_info(passport, True), status=201)


class RemovePassport(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        passport, installation = active_passport(request, pk)
        if not installation:
            return Response({'detail': 'Сэлбэг суурилуулаагүй байна.'}, status=400)
        form = RemovalInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        latest = installation.equipment.readings.order_by('-recorded_on', '-id').first()
        if data['removed_on'] < installation.installed_on or data['removed_on'] > timezone.localdate() or data['meter_hours'] < installation.meter_hours or (latest and (data['removed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': f'Техникийн сүүлийн бүртгэл {latest.recorded_on} · {latest.meter_hours} цаг. Салгасан өдөр өнөөдрөөс хойш байж болохгүй; огноо, мотоцаг сүүлийн бүртгэлээс бага байж болохгүй.' if latest else 'Суурилуулсан өдрөөс хойших огноо, мотоцаг оруулна уу.'}, status=400)
        evidence = save_file(passport, 'REMOVAL', data['photo'], request.user, installation.equipment)
        installation.removed_on = data['removed_on']
        installation.removed_meter_hours = data['meter_hours']
        installation.removal_reason = data['reason']
        installation.removal_evidence = evidence
        installation.save(update_fields=['removed_on', 'removed_meter_hours', 'removal_reason', 'removal_evidence'])
        MeterReading.objects.create(passport=passport, equipment=installation.equipment, recorded_on=data['removed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        return Response(passport_info(passport, True))


class PassportMaintenance(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        passport, installation = active_passport(request, pk)
        if not installation:
            return Response({'detail': 'Сэлбэг суурилуулаагүй байна.'}, status=400)
        form = MaintenanceInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        latest = installation.equipment.readings.order_by('-recorded_on', '-id').first()
        if data['performed_on'] < installation.installed_on or data['performed_on'] > timezone.localdate() or data['meter_hours'] < installation.meter_hours or (latest and (data['performed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': f'Техникийн сүүлийн бүртгэл {latest.recorded_on} · {latest.meter_hours} цаг. Засварын өдөр өнөөдрөөс хойш байж болохгүй; огноо, мотоцаг сүүлийн бүртгэлээс бага байж болохгүй.' if latest else 'Суурилуулсан өдрөөс хойших огноо, мотоцаг оруулна уу.'}, status=400)
        rule = get_object_or_404(UnitPMRule, pk=data['pm_rule_id'], passport=passport) if data.get('pm_rule_id') else None
        evidence = save_file(passport, 'MAINTENANCE', data['document'], request.user, installation.equipment)
        record = Maintenance.objects.create(passport=passport, performed_on=data['performed_on'], meter_hours=data['meter_hours'],
                                            part_hours=part_hours(passport, data['meter_hours'], data['performed_on']),
                                            pm_rule=rule, description=data['description'], evidence=evidence, created_by=request.user)
        MeterReading.objects.create(passport=passport, equipment=installation.equipment, recorded_on=data['performed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        return Response({'id': record.id}, status=201)


def visible_document(request, pk):
    org = member(request)
    document = get_object_or_404(EvidenceFile, pk=pk)
    if org.kind == Organization.MINE and not ((document.passport_id and document.passport.mine_id == org.id) or (document.equipment_id and document.equipment.mine_id == org.id)):
        raise Http404
    if org.kind == Organization.SUPPLIER and not (document.passport_id and document.passport.supplier_id == org.id):
        if document.passport_id:
            raise Http404
        reading = MeterReading.objects.filter(evidence=document).first()
        if not reading or not Installation.objects.filter(passport__supplier=org, equipment=reading.equipment,
                                                          installed_on__lte=reading.recorded_on).filter(
                                                              models.Q(removed_on__isnull=True) | models.Q(removed_on__gte=reading.recorded_on)).exists():
            raise Http404
    return document


class DownloadDocument(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        document = visible_document(request, pk)
        return FileResponse(document.file.open('rb'), as_attachment=True, filename=document.filename)


class VerifyDocument(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        document = visible_document(request, pk)
        upload = request.FILES.get('file')
        if upload is None:
            return Response({'detail': 'Шалгах файлаа оруулна уу.'}, status=400)
        submitted_hash = file_hash(upload)
        return Response({'match': submitted_hash == document.sha256, 'original_sha256': document.sha256, 'submitted_sha256': submitted_hash})
