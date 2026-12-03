from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('parts', '0005_offernotification')]

    operations = [
        migrations.AlterField(
            model_name='offernotification', name='offer',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='parts.supplieroffer'),
        ),
        migrations.AddField(
            model_name='offernotification', name='kind',
            field=models.CharField(choices=[('OFFER', 'Санал ирсэн'), ('SELECTED', 'Санал сонгосон')], default='OFFER', max_length=8),
        ),
    ]
