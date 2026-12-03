import os

from django.core.management.base import BaseCommand, CommandError

from apps.parts.chain import anchor
from apps.parts.models import ProofRecord


class Command(BaseCommand):
    help = 'Anchor pending installation, claim and decision hashes on the configured chain.'

    def handle(self, *args, **options):
        if not all(os.environ.get(name) for name in ('CHAIN_RPC_URL', 'CHAIN_RELAYER_PRIVATE_KEY', 'CHAIN_CONTRACT_ADDRESS')):
            raise CommandError('CHAIN_RPC_URL, CHAIN_RELAYER_PRIVATE_KEY, CHAIN_CONTRACT_ADDRESS тохируулна уу.')
        count = 0
        for proof in ProofRecord.objects.filter(tx_hash='').order_by('id'):
            try:
                anchor(proof)
            except Exception as error:
                raise CommandError(f'Proof #{proof.id}: {error}') from error
            count += 1
        self.stdout.write(f'Blockchain рүү илгээсэн бүртгэл: {count}')
