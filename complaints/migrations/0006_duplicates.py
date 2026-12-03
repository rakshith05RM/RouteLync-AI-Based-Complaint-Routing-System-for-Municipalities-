
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('complaints', '0005_routingcorrection'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='DuplicateFlag',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('similarity', models.FloatField()),
                ('reason', models.CharField(
                    help_text='Why it was compared: same street, nearby GPS or same ward',
                    max_length=40
                )),
                ('status', models.CharField(
                    choices=[
                        ('PENDING', 'Waiting for a person to decide'),
                        ('CONFIRMED', 'Confirmed duplicate'),
                        ('DISMISSED', 'Not a duplicate')
                    ],
                    default='PENDING',
                    max_length=10
                )),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-similarity', 'id'],
            },
        ),

        # Create foreign-key columns without constraints first.
        migrations.AddField(
            model_name='duplicateflag',
            name='complaint',
            field=models.ForeignKey(
                db_constraint=False,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='duplicate_flags',
                to='complaints.complaint'
            ),
        ),

        migrations.AddField(
            model_name='duplicateflag',
            name='possible_duplicate_of',
            field=models.ForeignKey(
                db_constraint=False,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='duplicate_reports',
                to='complaints.complaint'
            ),
        ),

        migrations.AddField(
            model_name='duplicateflag',
            name='reviewed_by',
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        # Add foreign-key constraints separately.
        migrations.AlterField(
            model_name='duplicateflag',
            name='complaint',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='duplicate_flags',
                to='complaints.complaint'
            ),
        ),

        migrations.AlterField(
            model_name='duplicateflag',
            name='possible_duplicate_of',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='duplicate_reports',
                to='complaints.complaint'
            ),
        ),

        migrations.AlterField(
            model_name='duplicateflag',
            name='reviewed_by',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AddConstraint(
            model_name='duplicateflag',
            constraint=models.UniqueConstraint(
                fields=('complaint', 'possible_duplicate_of'),
                name='uniq_duplicate_pair'
            ),
        ),

        migrations.AddConstraint(
            model_name='duplicateflag',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('complaint', models.F('possible_duplicate_of')),
                    _negated=True
                ),
                name='duplicate_not_itself'
            ),
        ),

        migrations.AddConstraint(
            model_name='duplicateflag',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('similarity__gte', 0),
                    ('similarity__lte', 1)
                ),
                name='duplicate_similarity_range'
            ),
        ),
    ]
