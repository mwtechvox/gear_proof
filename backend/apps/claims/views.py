from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Organization
from apps.accounts.permissions import member
from apps.parts.models import MeterReading, OfferNotification, Passport, ProofRecord
from apps.parts.proofs import record_proof
from apps.parts.serializers import part_hours, pm_info, warranty_info
from apps.parts.views import save_file

from .models import Claim
from .serializers import ClaimInput, DecisionInput, claim_info


def visible_claim(request, pk):
    org = member(request)
    field = 'passport__mine' if org.kind == Organization.MINE else 'passport__supplier'
    return get_object_or_404(Claim.objects.select_related('passport__mine', 'passport__supplier'), pk=pk, **{field: org})


class ClaimList(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        org = member(request)
        field = 'passport__mine' if org.kind == Organization.MINE else 'passport__supplier'
        claims = Claim.objects.filter(**{field: org}).select_related('passport__mine', 'passport__supplier').order_by('-created_at')
        return Response([claim_info(item) for item in claims])

    @transaction.atomic
    def post(self, request):
        org = member(request, Organization.MINE)
        form = ClaimInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        passport = get_object_or_404(Passport, pk=data['passport_id'], mine=org)
        installation = passport.installations.filter(removed_on__isnull=True).select_related('equipment').first()
        if not installation:
            return Response({'detail': 'Сэлбэг суурилуулаагүй байна.'}, status=400)
        if Claim.objects.filter(passport=passport, status=Claim.SUBMITTED).exists():
            return Response({'detail': 'Шийдвэрлээгүй нэхэмжлэл байна.'}, status=400)
        latest = installation.equipment.readings.order_by('-recorded_on', '-id').first()
        if data['failed_on'] < installation.installed_on or data['failed_on'] > timezone.localdate() or data['meter_hours'] < installation.meter_hours or (latest and (data['failed_on'] < latest.recorded_on or data['meter_hours'] < latest.meter_hours)):
            return Response({'detail': f'Техникийн сүүлийн бүртгэл {latest.recorded_on} · {latest.meter_hours} цаг. Эвдэрсэн өдөр өнөөдрөөс хойш байж болохгүй; огноо, мотоцаг сүүлийн бүртгэлээс бага байж болохгүй.' if latest else 'Суурилуулсан өдрөөс хойших огноо, мотоцаг оруулна уу.'}, status=400)
        hours = part_hours(passport, data['meter_hours'], data['failed_on'])
        terms = warranty_info(passport, data['failed_on'], data['meter_hours'])
        rules = pm_info(passport, data['failed_on'], hours)
        assessment = {'hours_used': hours, 'warranty_status': 'WITHIN' if terms['within_terms'] else 'OUTSIDE',
                      'pm_status': 'OVERDUE' if any(row['status'] == 'OVERDUE' for row in rules) else 'UNKNOWN' if not rules else 'OK',
                      'pm_rules': rules, 'evidence_status': 'ATTACHED'}
        evidence = save_file(passport, 'CLAIM', data['photo'], request.user, installation.equipment)
        claim = Claim.objects.create(passport=passport, installation=installation, failed_on=data['failed_on'],
                                     meter_hours=data['meter_hours'], description=data['description'], evidence=evidence,
                                     assessment=assessment, created_by=request.user)
        MeterReading.objects.create(passport=passport, equipment=installation.equipment, recorded_on=data['failed_on'],
                                    meter_hours=data['meter_hours'], evidence=evidence, created_by=request.user)
        record_proof(ProofRecord.CLAIM, claim.id, passport, request.user)
        offer = passport.supplieroffer_set.filter(selected=True).first()
        if offer:
            OfferNotification.objects.create(recipient=offer.created_by, claim=claim, kind=OfferNotification.CLAIM)
        return Response(claim_info(claim), status=201)


class ClaimDetail(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return Response(claim_info(visible_claim(request, pk)))


class ClaimDecision(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        org = member(request, Organization.SUPPLIER)
        claim = get_object_or_404(Claim.objects.select_for_update().select_related('passport__mine', 'passport__supplier'), pk=pk, passport__supplier=org)
        if claim.status != Claim.SUBMITTED:
            return Response({'detail': 'Нэхэмжлэлийг аль хэдийн шийдвэрлэсэн байна.'}, status=400)
        form = DecisionInput(data=request.data)
        form.is_valid(raise_exception=True)
        claim.status = form.validated_data['decision']
        claim.decision_reason = form.validated_data['reason']
        claim.decided_by = request.user
        claim.decided_at = timezone.now()
        claim.save(update_fields=['status', 'decision_reason', 'decided_by', 'decided_at'])
        record_proof(ProofRecord.DECISION, claim.id, claim.passport, request.user)
        OfferNotification.objects.create(recipient=claim.created_by, claim=claim, kind=OfferNotification.DECISION)
        return Response(claim_info(claim))
