import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Membership, Organization
from apps.claims.models import Claim
from apps.parts.models import (Equipment, Installation, Maintenance, MeterReading, PartDefinition,
                               Passport, PMRule, Receipt, Transfer, UnitPMRule)
from apps.parts.views import save_file


def demo_file(label):
    return ContentFile(f'DEMO ONLY — {label}. This is a sample record, not a field photograph.\n'.encode(), name=f'demo-{label}.txt')


class Command(BaseCommand):
    help = 'Create one sample mine, supplier, part definition, unit and claim without replacing existing data.'

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.environ.get('DEMO_PASSWORD', '')
        if not password:
            raise CommandError('Set DEMO_PASSWORD before seeding.')
        admin_username = os.environ.get('ADMIN_USERNAME', '')
        admin_password = os.environ.get('ADMIN_PASSWORD', '')
        if admin_username and admin_password and not get_user_model().objects.filter(username=admin_username).exists():
            get_user_model().objects.create_superuser(username=admin_username, password=admin_password)
        if Organization.objects.filter(name='Demo уурхай', kind=Organization.MINE).exists():
            self.stdout.write('Demo data already exists; no changes made.')
            return

        mine = Organization.objects.create(name='Demo уурхай', kind=Organization.MINE)
        supplier = Organization.objects.create(name='Demo нийлүүлэгч', kind=Organization.SUPPLIER)
        users = {}
        for username, org in [('mine_demo', mine), ('supplier_demo', supplier)]:
            user = get_user_model().objects.create_user(username=username, password=password)
            Membership.objects.create(user=user, organization=org)
            users[username] = user
        equipment = Equipment.objects.create(mine=mine, code='EX-014', name='Экскаватор EX-014')
        definition = PartDefinition.objects.create(supplier=supplier, name='Гидравлик насос', manufacturer='Demo үйлдвэрлэгч',
                                                   oem_number='OEM-DEMO-001', expected_life_hours=3000,
                                                   warranty_months=12, warranty_hours=2000)
        rule = PMRule.objects.create(definition=definition, name='Насосны үзлэг', interval_hours=250, grace_hours=20)
        today = timezone.localdate()
        passport = Passport.objects.create(supplier=supplier, mine=mine, definition=definition, serial='PUMP-DEMO-001',
                                           part_name=definition.name, manufacturer=definition.manufacturer,
                                           expected_life_hours=definition.expected_life_hours,
                                           warranty_months=definition.warranty_months, warranty_hours=definition.warranty_hours,
                                           created_by=users['supplier_demo'])
        Passport.objects.filter(pk=passport.pk).update(created_at=timezone.now() - timedelta(days=65))
        save_file(passport, 'CERTIFICATE', demo_file('certificate'), users['supplier_demo'])
        UnitPMRule.objects.create(passport=passport, name=rule.name, interval_hours=rule.interval_hours, grace_hours=rule.grace_hours)
        transfer = Transfer.objects.create(passport=passport, mine=mine, status=Transfer.ACCEPTED,
                                           offered_by=users['supplier_demo'], responded_by=users['mine_demo'], responded_at=timezone.now() - timedelta(days=62))
        Transfer.objects.filter(pk=transfer.pk).update(offered_at=timezone.now() - timedelta(days=65))
        receipt = Receipt.objects.create(passport=passport, received_by=users['mine_demo'])
        Receipt.objects.filter(pk=receipt.pk).update(received_at=timezone.now() - timedelta(days=62))
        installation_file = save_file(passport, 'INSTALLATION', demo_file('installation-meter'), users['mine_demo'], equipment)
        installation = Installation.objects.create(passport=passport, equipment=equipment, installed_on=today - timedelta(days=60),
                                                   meter_hours=12400, evidence=installation_file, created_by=users['mine_demo'])
        MeterReading.objects.create(passport=passport, equipment=equipment, recorded_on=installation.installed_on,
                                    meter_hours=12400, evidence=installation_file, created_by=users['mine_demo'])
        reading_file = save_file(None, 'METER', demo_file('reading-meter'), users['mine_demo'], equipment)
        MeterReading.objects.create(equipment=equipment, recorded_on=today - timedelta(days=10), meter_hours=13000,
                                    evidence=reading_file, created_by=users['mine_demo'])
        maintenance_file = save_file(passport, 'MAINTENANCE', demo_file('maintenance'), users['mine_demo'], equipment)
        Maintenance.objects.create(passport=passport, equipment=equipment, performed_on=today - timedelta(days=25), meter_hours=12800,
                                   part_hours=400, description='Төлөвлөгөөт үйлчилгээний жишээ бүртгэл',
                                   pm_rule=passport.pm_rules.first(), evidence=maintenance_file, created_by=users['mine_demo'])
        MeterReading.objects.create(passport=passport, equipment=equipment, recorded_on=today - timedelta(days=25),
                                    meter_hours=12800, evidence=maintenance_file, created_by=users['mine_demo'])
        claim_file = save_file(passport, 'CLAIM', demo_file('failure'), users['mine_demo'], equipment)
        Claim.objects.create(passport=passport, installation=installation, failed_on=today, meter_hours=13120,
                             description='720 цаг ажилласны дараах эвдрэлийн жишээ нэхэмжлэл',
                             assessment={'hours_used': 720, 'warranty_status': 'WITHIN', 'pm_status': 'OVERDUE', 'evidence_status': 'ATTACHED'},
                             evidence=claim_file, created_by=users['mine_demo'])
        MeterReading.objects.create(passport=passport, equipment=equipment, recorded_on=today, meter_hours=13120,
                                    evidence=claim_file, created_by=users['mine_demo'])
        self.stdout.write('Created demo users mine_demo and supplier_demo, passport PUMP-DEMO-001, and one claim.')
