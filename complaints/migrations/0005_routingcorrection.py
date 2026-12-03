
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('complaints', '0004_escalation_feedback'),
        ('departments', '0001_initial'),
        ('ml_engine', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='RoutingCorrection',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('ai_was_correct', models.BooleanField(
                    help_text="The administrator confirmed the model's suggestion"
                )),
                ('was_unrouted', models.BooleanField(
                    help_text='The complaint was waiting in the verification queue'
                )),
                ('note', models.CharField(blank=True, max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-created_at', '-id'],
            },
        ),

        # Create foreign-key columns first, without constraints.
        migrations.AddField(
            model_name='routingcorrection',
            name='complaint',
            field=models.ForeignKey(
                db_constraint=False,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='routing_corrections',
                to='complaints.complaint'
            ),
        ),

        migrations.AddField(
            model_name='routingcorrection',
            name='corrected_by',
            field=models.ForeignKey(
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AddField(
            model_name='routingcorrection',
            name='corrected_department',
            field=models.ForeignKey(
                db_constraint=False,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='+',
                to='departments.department'
            ),
        ),

        migrations.AddField(
            model_name='routingcorrection',
            name='predicted_department',
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='+',
                to='departments.department'
            ),
        ),

        migrations.AddField(
            model_name='routingcorrection',
            name='training_sample',
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to='ml_engine.trainingsample'
            ),
        ),

        # Add the foreign-key constraints separately.
        migrations.AlterField(
            model_name='routingcorrection',
            name='complaint',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='routing_corrections',
                to='complaints.complaint'
            ),
        ),

        migrations.AlterField(
            model_name='routingcorrection',
            name='corrected_by',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AlterField(
            model_name='routingcorrection',
            name='corrected_department',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='+',
                to='departments.department'
            ),
        ),

        migrations.AlterField(
            model_name='routingcorrection',
            name='predicted_department',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='+',
                to='departments.department'
            ),
        ),

        migrations.AlterField(
            model_name='routingcorrection',
            name='training_sample',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to='ml_engine.trainingsample'
            ),
        ),
    ]
