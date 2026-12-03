from django.db import transaction
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Organization
from apps.accounts.permissions import member

from .models import Equipment, Installation, Maintenance, MeterReading, OfferNotification, PartDefinition, PartRequest, Passport, ProofRecord, SupplierOffer
from .proofs import record_proof
from .serializers import equipment_info, equipment_meter
from .views import save_file


class SupplierPartInput(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    manufacturer = serializers.CharField(max_length=200)
    oem_number = serializers.CharField(max_length=100)
    serial = serializers.CharField(max_length=100)


class RequestInput(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)


class OfferInput(serializers.Serializer):
    passport_id = serializers.IntegerField(min_value=1)
    warranty_hours = serializers.IntegerField(min_value=1)
    instructions = serializers.FileField()

    def validate_instructions(self, value):
        if not value.name.lower().endswith('.pdf'):
            raise serializers.ValidationError('PDF заавар оруулна уу.')
        return value


class SelectInput(serializers.Serializer):
    installed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    confirmed_serial = serializers.CharField(max_length=100)
    label_photo = serializers.FileField()

    def validate_label_photo(self, value):
        if not value.content_type.startswith('image/'):
            raise serializers.ValidationError('Серийн шошгын зураг оруулна уу.')
        return value


class MeterInput(serializers.Serializer):
    recorded_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)


class WorkInput(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=[Maintenance.REPAIR, Maintenance.INSPECTION])
    performed_on = serializers.DateField()
    meter_hours = serializers.IntegerField(min_value=0)
    description = serializers.CharField()


def supplier_part_info(item):
    installation = item.installations.filter(removed_on__isnull=True).select_related('equipment').first()
    return {'id': item.id, 'name': item.part_name, 'manufacturer': item.manufacturer,
            'oem_number': item.definition.oem_number if item.definition_id else '', 'serial': item.serial,
            'mine': item.mine.name if item.mine_id else None,
            'equipment': installation.equipment.code if installation else None}


def offer_info(item):
    return {'id': item.id, 'supplier': item.supplier.name, 'passport_id': item.passport_id,
            'part_name': item.passport.part_name, 'manufacturer': item.passport.manufacturer,
            'oem_number': item.passport.definition.oem_number if item.passport.definition_id else '',
            'serial': item.passport.serial, 'warranty_hours': item.warranty_hours,
            'instructions_name': item.instructions.name.rsplit('/', 1)[-1], 'selected': item.selected}


def request_info(item, org):
    offers = item.offers.select_related('supplier', 'passport__definition').order_by('id')
    if org.kind == Organization.SUPPLIER:
        offers = offers.filter(supplier=org)
    return {'id': item.id, 'equipment_id': item.equipment_id, 'equipment_code': item.equipment.code,
            'equipment_name': item.equipment.name, 'mine': item.equipment.mine.name, 'name': item.name,
            'description': item.description, 'status': item.status, 'created_at': item.created_at.isoformat(),
            'offers': [offer_info(offer) for offer in offers]}


class SupplierParts(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        supplier = member(request, Organization.SUPPLIER)
        items = Passport.objects.filter(supplier=supplier).select_related('definition', 'mine').order_by('-created_at')
        return Response([supplier_part_info(item) for item in items])

    @transaction.atomic
    def post(self, request):
        supplier = member(request, Organization.SUPPLIER)
        form = SupplierPartInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        if Passport.objects.filter(serial=data['serial']).exists():
            return Response({'detail': 'Энэ серийн дугаар бүртгэлтэй байна.'}, status=400)
        definition, _ = PartDefinition.objects.get_or_create(
            supplier=supplier, name=data['name'], manufacturer=data['manufacturer'], oem_number=data['oem_number'],
        )
        item = Passport.objects.create(supplier=supplier, definition=definition, serial=data['serial'],
                                       part_name=data['name'], manufacturer=data['manufacturer'], created_by=request.user)
        return Response(supplier_part_info(item), status=201)


class Requests(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = member(request)
        if org.kind == Organization.MINE:
            items = PartRequest.objects.filter(equipment__mine=org)
        else:
            items = PartRequest.objects.filter(Q(status=PartRequest.OPEN) | Q(offers__supplier=org)).distinct()
        items = items.select_related('equipment__mine').order_by('-created_at')
        return Response([request_info(item, org) for item in items])

    def post(self, request):
        mine = member(request, Organization.MINE)
        form = RequestInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        equipment = get_object_or_404(Equipment, pk=data['equipment_id'], mine=mine)
        item = PartRequest.objects.create(equipment=equipment, name=data['name'],
                                          description=data.get('description', ''), created_by=request.user)
        return Response(request_info(item, mine), status=201)


class RequestOffers(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        supplier = member(request, Organization.SUPPLIER)
        part_request = get_object_or_404(PartRequest.objects.select_for_update(), pk=pk, status=PartRequest.OPEN)
        form = OfferInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        passport = get_object_or_404(Passport, pk=data['passport_id'], supplier=supplier, mine__isnull=True)
        if passport.installations.exists() or SupplierOffer.objects.filter(passport=passport, request__status=PartRequest.OPEN).exists():
            return Response({'detail': 'Энэ сэлбэг өөр нээлттэй хүсэлтэд санал болгогдсон байна.'}, status=400)
        offer = SupplierOffer.objects.create(request=part_request, supplier=supplier, passport=passport,
                                            warranty_hours=data['warranty_hours'], instructions=data['instructions'],
                                            created_by=request.user)
        OfferNotification.objects.create(recipient=part_request.created_by, offer=offer)
        return Response(offer_info(offer), status=201)


class OfferNotifications(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        member(request)
        items = OfferNotification.objects.filter(recipient=request.user).select_related(
            'offer__supplier', 'offer__passport', 'offer__request__equipment__mine',
            'claim__passport__mine', 'claim__passport__supplier').order_by('-created_at')
        result = []
        for item in items:
            if item.kind == OfferNotification.CLAIM:
                message = f'{item.claim.passport.mine.name} · {item.claim.passport.part_name} сэлбэгийн эвдрэлийн хүсэлт ирлээ.'
                url = f'/claims?claim={item.claim_id}'
            elif item.kind == OfferNotification.DECISION:
                message = f'{item.claim.passport.supplier.name} · {item.claim.passport.part_name} сэлбэгийн эвдрэлийн хүсэлтийг шийдвэрлэлээ.'
                url = f'/claims?claim={item.claim_id}'
            elif item.kind == OfferNotification.SELECTED:
                message = f'{item.offer.request.equipment.mine.name} · {item.offer.passport.part_name} сэлбэгийн таны саналыг сонгож техникт холболоо.'
                url = f'/supplied?offer={item.offer_id}'
            else:
                message = f'{item.offer.supplier.name} · {item.offer.request.equipment.code} техникийн {item.offer.request.name} хүсэлтэд санал ирүүллээ.'
                url = f'/requests?request={item.offer.request_id}'
            result.append({'id': item.id, 'url': url, 'message': message,
                           'created_at': item.created_at, 'read': item.read_at is not None})
        return Response(result)


class ReadOfferNotification(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        member(request)
        item = get_object_or_404(OfferNotification, pk=pk, recipient=request.user)
        if item.read_at is None:
            item.read_at = timezone.now()
            item.save(update_fields=['read_at'])
        return Response({'ok': True})


class SelectOffer(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, pk):
        mine = member(request, Organization.MINE)
        offer = get_object_or_404(SupplierOffer.objects.select_related('request__equipment'), pk=pk, request__equipment__mine=mine)
        part_request = get_object_or_404(PartRequest.objects.select_for_update(), pk=offer.request_id, status=PartRequest.OPEN)
        passport = get_object_or_404(Passport.objects.select_for_update(), pk=offer.passport_id, mine__isnull=True)
        form = SelectInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        if data['confirmed_serial'] != passport.serial:
            return Response({'detail': 'Шошгын серийн дугаар саналын сэлбэгтэй таарахгүй байна.'}, status=400)
        equipment = part_request.equipment
        latest = equipment.readings.order_by('-recorded_on', '-id').first()
        if data['installed_on'] > timezone.localdate() or (latest and (data['installed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': f'Техникийн сүүлийн бүртгэл {latest.recorded_on} · {latest.meter_hours} цаг. Үүнээс хойших огноо, багагүй мотоцаг оруулна уу.' if latest else 'Ирээдүйн огноо оруулах боломжгүй.'}, status=400)
        passport.mine = mine
        passport.warranty_months = None
        passport.warranty_days = None
        passport.warranty_hours = offer.warranty_hours
        passport.save(update_fields=['mine', 'warranty_months', 'warranty_days', 'warranty_hours'])
        offer.selected = True
        offer.save(update_fields=['selected'])
        part_request.status = PartRequest.CONNECTED
        part_request.save(update_fields=['status'])
        evidence = save_file(passport, 'SERIAL_LABEL', data['label_photo'], request.user, equipment)
        installation = Installation.objects.create(passport=passport, equipment=equipment, installed_on=data['installed_on'],
                                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        MeterReading.objects.create(passport=passport, equipment=equipment, recorded_on=data['installed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        record_proof(ProofRecord.INSTALL, installation.id, passport, request.user)
        OfferNotification.objects.create(recipient=offer.created_by, offer=offer, kind=OfferNotification.SELECTED)
        return Response(request_info(part_request, mine))


class OfferInstructions(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        org = member(request)
        offer = get_object_or_404(SupplierOffer.objects.select_related('request__equipment'), pk=pk)
        if org.id not in (offer.supplier_id, offer.request.equipment.mine_id):
            return Response({'detail': 'Энэ файлыг үзэх эрхгүй байна.'}, status=403)
        return FileResponse(offer.instructions.open('rb'), content_type='application/pdf', filename=offer.instructions.name.rsplit('/', 1)[-1])


class Meters(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mine = member(request, Organization.MINE)
        result = []
        for equipment in Equipment.objects.filter(mine=mine).order_by('code'):
            readings = [{'id': row.id, 'recorded_on': row.recorded_on.isoformat(), 'meter_hours': row.meter_hours}
                        for row in equipment.readings.order_by('-recorded_on', '-id')]
            result.append({**equipment_info(equipment), 'meter_hours': equipment_meter(equipment), 'readings': readings})
        return Response(result)


class AddMeter(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        mine = member(request, Organization.MINE)
        equipment = get_object_or_404(Equipment, pk=pk, mine=mine)
        form = MeterInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        latest = equipment.readings.order_by('-recorded_on', '-id').first()
        if data['recorded_on'] > timezone.localdate() or (latest and (data['recorded_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': 'Сүүлийн бүртгэлээс хойших огноо, багагүй мотоцаг оруулна уу.'}, status=400)
        row = MeterReading.objects.create(equipment=equipment, recorded_on=data['recorded_on'],
                                          meter_hours=data['meter_hours'], created_by=request.user)
        return Response({'id': row.id}, status=201)


class Work(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mine = member(request, Organization.MINE)
        equipment = get_object_or_404(Equipment, pk=request.query_params.get('equipment_id'), mine=mine)
        return Response([{'id': row.id, 'kind': row.kind, 'performed_on': row.performed_on.isoformat(),
                          'meter_hours': row.meter_hours, 'description': row.description}
                         for row in equipment.work_entries.order_by('-performed_on', '-id')])

    @transaction.atomic
    def post(self, request):
        mine = member(request, Organization.MINE)
        form = WorkInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        equipment = get_object_or_404(Equipment, pk=data['equipment_id'], mine=mine)
        latest = equipment.readings.order_by('-recorded_on', '-id').first()
        if data['performed_on'] > timezone.localdate() or (latest and (data['performed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': 'Сүүлийн мотоцагийн бүртгэлээс хойших огноо, багагүй мотоцаг оруулна уу.'}, status=400)
        row = Maintenance.objects.create(equipment=equipment, kind=data['kind'], performed_on=data['performed_on'],
                                         meter_hours=data['meter_hours'], description=data['description'], created_by=request.user)
        MeterReading.objects.create(equipment=equipment, recorded_on=data['performed_on'],
                                    meter_hours=data['meter_hours'], created_by=request.user)
        return Response({'id': row.id}, status=201)


class SuppliedHistory(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        supplier = member(request, Organization.SUPPLIER)
        result = []
        installations = Installation.objects.filter(passport__supplier=supplier).select_related('passport__mine', 'equipment').order_by('-installed_on', '-id')
        for installation in installations:
            readings = installation.equipment.readings.filter(created_at__gte=installation.created_at).filter(
                Q(recorded_on__gt=installation.installed_on) |
                Q(recorded_on=installation.installed_on, meter_hours__gte=installation.meter_hours))
            work = installation.equipment.work_entries.filter(created_at__gte=installation.created_at).filter(
                Q(performed_on__gt=installation.installed_on) |
                Q(performed_on=installation.installed_on, meter_hours__gte=installation.meter_hours))
            if installation.removed_on:
                readings = readings.filter(recorded_on__lte=installation.removed_on)
                work = work.filter(performed_on__lte=installation.removed_on)
            latest = readings.order_by('-recorded_on', '-id').first()
            end_meter = installation.removed_meter_hours if installation.removed_meter_hours is not None else latest.meter_hours if latest else installation.meter_hours
            offer = SupplierOffer.objects.filter(passport=installation.passport, selected=True).first()
            result.append({'passport_id': installation.passport_id, 'label_evidence_id': installation.evidence_id,
                           'serial': installation.passport.serial, 'part_name': installation.passport.part_name,
                           'mine': installation.passport.mine.name if installation.passport.mine_id else '',
                           'equipment_code': installation.equipment.code, 'equipment_name': installation.equipment.name,
                           'installed_on': installation.installed_on.isoformat(), 'removed_on': installation.removed_on.isoformat() if installation.removed_on else None,
                           'start_meter': installation.meter_hours, 'current_meter': end_meter,
                           'hours_used': max(0, end_meter - installation.meter_hours),
                           'warranty_hours': installation.passport.warranty_hours,
                           'offer_id': offer.id if offer else None,
                           'readings': [{'recorded_on': row.recorded_on.isoformat(), 'meter_hours': row.meter_hours}
                                        for row in readings.order_by('-recorded_on', '-id')],
                           'work': [{'kind': row.kind, 'performed_on': row.performed_on.isoformat(),
                                    'meter_hours': row.meter_hours, 'description': row.description}
                                   for row in work.order_by('-performed_on', '-id')]})
        return Response(result)
