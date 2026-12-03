from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('parts', '0006_offernotification_selection'),
        ('claims', '0002_claim_assessment_claim_installation'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='offernotification', name='offer',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to='parts.supplieroffer'),
        ),
        migrations.AddField(
            model_name='offernotification', name='claim',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to='claims.claim'),
        ),
        migrations.AlterField(
            model_name='offernotification', name='kind',
            field=models.CharField(choices=[('OFFER', 'Санал ирсэн'), ('SELECTED', 'Санал сонгосон'), ('CLAIM', 'Эвдрэл'), ('DECISION', 'Шийдвэр')], default='OFFER', max_length=8),
        ),
        migrations.CreateModel(
            name='ProofRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('INSTALL', 'Холболт'), ('CLAIM', 'Эвдрэл'), ('DECISION', 'Шийдвэр')], max_length=8)),
                ('record_id', models.PositiveBigIntegerField()),
                ('snapshot', models.JSONField()),
                ('digest', models.CharField(max_length=64)),
                ('chain_id', models.PositiveBigIntegerField(blank=True, null=True)),
                ('contract_address', models.CharField(blank=True, max_length=42)),
                ('tx_hash', models.CharField(blank=True, max_length=66)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('passport', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='parts.passport')),
            ],
        ),
        migrations.AddConstraint(model_name='proofrecord', constraint=models.UniqueConstraint(fields=('kind', 'record_id'), name='one_proof_per_event')),
    ]
