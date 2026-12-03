from django.shortcuts import get_object_or_404
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Organization
from apps.accounts.permissions import member

from .chain import chain_status
from .models import Passport, ProofRecord
from .proofs import digest, file_digest, snapshot_for


def visible_proof(request, pk):
    org = member(request)
    field = 'passport__mine' if org.kind == Organization.MINE else 'passport__supplier'
    return get_object_or_404(ProofRecord.objects.select_related('passport'), pk=pk, **{field: org})


def proof_info(proof):
    try:
        content_match = digest(snapshot_for(proof.kind, proof.record_id)) == proof.digest
    except (OSError, ValueError):
        content_match = False
    try:
        network = chain_status(proof)
    except (OSError, ValueError, KeyError):
        network = 'UNAVAILABLE'
    return {'id': proof.id, 'kind': proof.kind, 'record_id': proof.record_id,
            'digest': proof.digest, 'content_match': content_match,
            'chain_status': network, 'chain_id': proof.chain_id,
            'tx_hash': proof.tx_hash, 'created_at': proof.created_at,
            'contract_address': proof.contract_address,
            'created_by': proof.created_by.username}


class ProofList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = member(request)
        field = 'mine' if org.kind == Organization.MINE else 'supplier'
        passport = get_object_or_404(Passport, pk=request.query_params.get('passport_id'), **{field: org})
        return Response([proof_info(proof) for proof in ProofRecord.objects.filter(passport=passport).order_by('id')])


class VerifyProof(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        proof = visible_proof(request, pk)
        result = proof_info(proof)
        upload = request.FILES.get('file')
        if upload:
            expected = proof.snapshot.get('label_photo_sha256') or proof.snapshot.get('photo_sha256')
            result['uploaded_file_match'] = file_digest(upload) == expected if expected else False
        return Response(result)
