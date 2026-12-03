from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('parts', '0001_initial'),
    ]
    operations = [
        migrations.CreateModel(
            name='Claim',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ('failed_on', models.DateField()),
                ('meter_hours', models.PositiveIntegerField()),
                ('description', models.TextField()),
                ('status', models.CharField(choices=[('SUBMITTED', 'Илгээсэн'), ('ACCEPTED', 'Зөвшөөрсөн'), ('REJECTED', 'Татгалзсан')], default='SUBMITTED', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('decision_reason', models.TextField(blank=True)),
                ('decided_at', models.DateTimeField(blank=True, null=True)),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_claims', to=settings.AUTH_USER_MODEL)),
                ('decided_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='decided_claims', to=settings.AUTH_USER_MODEL)),
                ('evidence', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='parts.evidencefile')),
                ('passport', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='claims', to='parts.passport')),
            ],
        ),
    ]
