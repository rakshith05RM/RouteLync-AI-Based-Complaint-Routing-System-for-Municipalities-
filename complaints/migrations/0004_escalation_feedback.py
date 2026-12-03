
import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('complaints', '0003_workflow'),
        ('departments', '0001_initial'),
        ('ml_engine', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='EscalationEvent',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('level', models.PositiveSmallIntegerField(
                    choices=[(1, 'Department Head'), (2, 'Administrator')]
                )),
                ('reason', models.CharField(max_length=255)),
                ('automatic', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['created_at', 'id']},
        ),

        migrations.CreateModel(
            name='Feedback',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('rating', models.PositiveSmallIntegerField(
                    validators=[
                        django.core.validators.MinValueValidator(1),
                        django.core.validators.MaxValueValidator(5)
                    ]
                )),
                ('comment', models.CharField(blank=True, max_length=500)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),

        migrations.AddField(
            model_name='complaint',
            name='escalation_level',
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text='0 none, 1 Department Head, 2 Administrator'
            ),
        ),

        migrations.AddField(
            model_name='complaint',
            name='sla_warned_at',
            field=models.DateTimeField(
                blank=True,
                help_text="When the 'approaching deadline' warning was sent",
                null=True
            ),
        ),

        migrations.AlterField(
            model_name='complaint',
            name='status',
            field=models.CharField(
                choices=[
                    ('SUBMITTED', 'Submitted'),
                    ('AI_PROCESSING', 'AI processing'),
                    ('NEEDS_VERIFICATION', 'Needs verification'),
                    ('DEPARTMENT_ASSIGNED', 'Department assigned'),
                    ('PENDING', 'Pending'),
                    ('ASSIGNED_TO_WORKER', 'Assigned to field worker'),
                    ('IN_PROGRESS', 'In progress'),
                    ('RESOLVED', 'Resolved'),
                    ('CLOSED', 'Closed'),
                    ('REJECTED', 'Rejected'),
                    ('REOPENED', 'Reopened')
                ],
                default='SUBMITTED',
                max_length=25
            ),
        ),

        migrations.AlterField(
            model_name='complaintstatushistory',
            name='to_status',
            field=models.CharField(
                choices=[
                    ('SUBMITTED', 'Submitted'),
                    ('AI_PROCESSING', 'AI processing'),
                    ('NEEDS_VERIFICATION', 'Needs verification'),
                    ('DEPARTMENT_ASSIGNED', 'Department assigned'),
                    ('PENDING', 'Pending'),
                    ('ASSIGNED_TO_WORKER', 'Assigned to field worker'),
                    ('IN_PROGRESS', 'In progress'),
                    ('RESOLVED', 'Resolved'),
                    ('CLOSED', 'Closed'),
                    ('REJECTED', 'Rejected'),
                    ('REOPENED', 'Reopened')
                ],
                max_length=25
            ),
        ),

        migrations.AddConstraint(
            model_name='complaint',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('escalation_level__gte', 0),
                    ('escalation_level__lte', 2)
                ),
                name='cmp_escalation_level_range'
            ),
        ),

        # EscalationEvent foreign-key columns are added before constraints.
        migrations.AddField(
            model_name='escalationevent',
            name='complaint',
            field=models.ForeignKey(
                db_constraint=False,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='escalations',
                to='complaints.complaint'
            ),
        ),

        migrations.AddField(
            model_name='escalationevent',
            name='escalated_to',
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                help_text='The Department Head for level 1; empty for level 2 (all administrators)',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AddField(
            model_name='escalationevent',
            name='triggered_by',
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                help_text='Empty when the system escalated automatically',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        # Add escalation foreign-key constraints separately.
        migrations.AlterField(
            model_name='escalationevent',
            name='complaint',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='escalations',
                to='complaints.complaint'
            ),
        ),

        migrations.AlterField(
            model_name='escalationevent',
            name='escalated_to',
            field=models.ForeignKey(
                blank=True,
                help_text='The Department Head for level 1; empty for level 2 (all administrators)',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AlterField(
            model_name='escalationevent',
            name='triggered_by',
            field=models.ForeignKey(
                blank=True,
                help_text='Empty when the system escalated automatically',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        # Create Feedback.complaint as a normal FK in the database,
        # then add its FK constraint separately. Keep OneToOneField
        # in Django's migration state.
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AddField(
                    model_name='feedback',
                    name='complaint',
                    field=models.ForeignKey(
                        db_constraint=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='feedback',
                        to='complaints.complaint'
                    ),
                ),
                migrations.AlterField(
                    model_name='feedback',
                    name='complaint',
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='feedback',
                        to='complaints.complaint'
                    ),
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name='feedback',
                    name='complaint',
                    field=models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='feedback',
                        to='complaints.complaint'
                    ),
                ),
            ],
        ),

        # Add the OneToOne uniqueness after complaint_id exists.
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AddConstraint(
                    model_name='feedback',
                    constraint=models.UniqueConstraint(
                        fields=('complaint',),
                        name='feedback_complaint_unique'
                    ),
                ),
            ],
            state_operations=[],
        ),

        migrations.AddIndex(
            model_name='escalationevent',
            index=models.Index(
                fields=['complaint', 'level'],
                name='esc_complaint_level_idx'
            ),
        ),

        migrations.AddConstraint(
            model_name='feedback',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('rating__gte', 1),
                    ('rating__lte', 5)
                ),
                name='feedback_rating_1_to_5'
            ),
        ),
    ]
