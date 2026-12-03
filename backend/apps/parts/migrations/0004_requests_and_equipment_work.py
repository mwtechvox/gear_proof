from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def preserve_work_equipment(apps, schema_editor):
    Maintenance = apps.get_model('parts', 'Maintenance')
    Installation = apps.get_model('parts', 'Installation')
    for record in Maintenance.objects.filter(passport__isnull=False):
        installation = Installation.objects.filter(passport_id=record.passport_id, installed_on__lte=record.performed_on).order_by('-installed_on', '-id').first()
        if installation:
            record.equipment_id = installation.equipment_id
            record.save(update_fields=['equipment'])


class Migration(migrations.Migration):
    dependencies = [
        ('parts', '0003_preserve_existing_data'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='installation', name='evidence',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='parts.evidencefile'),
        ),
        migrations.AlterField(
            model_name='meterreading', name='evidence',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='parts.evidencefile'),
        ),
        migrations.AlterField(
            model_name='maintenance', name='passport',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='maintenances', to='parts.passport'),
        ),
        migrations.AlterField(
            model_name='maintenance', name='evidence',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='parts.evidencefile'),
        ),
        migrations.AddField(
            model_name='maintenance', name='equipment',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='work_entries', to='parts.equipment'),
        ),
        migrations.AddField(
            model_name='maintenance', name='kind',
            field=models.CharField(choices=[('REPAIR', 'Засвар'), ('INSPECTION', 'Үзлэг')], default='REPAIR', max_length=10),
        ),
        migrations.CreateModel(
            name='PartRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('status', models.CharField(choices=[('OPEN', 'Нээлттэй'), ('CONNECTED', 'Холбосон')], default='OPEN', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('equipment', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='part_requests', to='parts.equipment')),
            ],
        ),
        migrations.CreateModel(
            name='SupplierOffer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('warranty_hours', models.PositiveIntegerField()),
                ('instructions', models.FileField(upload_to='instructions/')),
                ('selected', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('passport', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='parts.passport')),
                ('request', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='offers', to='parts.partrequest')),
                ('supplier', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='accounts.organization')),
            ],
        ),
        migrations.AddConstraint(
            model_name='supplieroffer',
            constraint=models.UniqueConstraint(condition=models.Q(selected=True), fields=('request',), name='one_selected_offer_per_request'),
        ),
        migrations.RunPython(preserve_work_equipment, migrations.RunPython.noop),
    ]
