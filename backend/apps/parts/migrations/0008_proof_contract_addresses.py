from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('parts', '0007_proof_and_claim_notifications')]

    operations = [
        migrations.AddField(
            model_name='proofrecord', name='relayer_address',
            field=models.CharField(blank=True, max_length=42),
        ),
    ]
