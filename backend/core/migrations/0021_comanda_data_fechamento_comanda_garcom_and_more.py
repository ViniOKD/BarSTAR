
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0020_merge_0017_merge_20261109_1951_0019_garcom_senha'),
        ('core', '0018_comanda_data_fechamento_comanda_valor_total'),
    ]

    operations = [
        migrations.AddField(
            model_name='comanda',
            name='garcom',
            field=models.ForeignKey(
                blank=True,
                db_column='id_garcom',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='comandas_atendidas',
                to='core.garcom',
            ),
        ),
        migrations.AddIndex(
            model_name='comanda',
            index=models.Index(
                fields=['ativa', 'data_fechamento'],
                name='comanda_ativa_e19320_idx',
            ),
        ),
        migrations.AddIndex(
            model_name='comanda',
            index=models.Index(
                fields=['mesa'],
                name='comanda_id_mesa_03b683_idx',
            ),
        ),
        migrations.AddIndex(
            model_name='comanda',
            index=models.Index(
                fields=['garcom'],
                name='comanda_id_garc_d145f3_idx',
            ),
        ),
    ]
