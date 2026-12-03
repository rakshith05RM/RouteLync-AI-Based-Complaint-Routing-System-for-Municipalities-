
import complaints.models.attempts
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('complaints', '0007_resolution_photo'),
        ('departments', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='SubmissionAttempt',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('title', models.CharField(blank=True, max_length=120)),
                ('description', models.TextField(blank=True, max_length=2000)),
                ('street', models.CharField(blank=True, max_length=150)),
                ('landmark', models.CharField(blank=True, max_length=150)),
                ('building', models.CharField(blank=True, max_length=150)),
                ('address_text', models.CharField(blank=True, max_length=300)),
                ('latitude', models.DecimalField(
                    blank=True, decimal_places=6, max_digits=9, null=True
                )),
                ('longitude', models.DecimalField(
                    blank=True, decimal_places=6, max_digits=9, null=True
                )),
                ('image', models.ImageField(
                    blank=True,
                    upload_to=complaints.models.attempts.attempt_image_path
                )),
                ('reason_code', models.CharField(max_length=20)),
                ('reason_label', models.CharField(max_length=60)),
                ('message', models.CharField(max_length=400)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'ordering': ['-updated_at', '-id'],
            },
        ),

        # Create foreign-key columns without constraints first.
        migrations.AddField(
            model_name='submissionattempt',
            name='citizen',
            field=models.ForeignKey(
                db_constraint=False,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='submission_attempts',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AddField(
            model_name='submissionattempt',
            name='ward',
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to='departments.ward'
            ),
        ),

        # Add foreign-key constraints separately.
        migrations.AlterField(
            model_name='submissionattempt',
            name='citizen',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='submission_attempts',
                to=settings.AUTH_USER_MODEL
            ),
        ),

        migrations.AlterField(
            model_name='submissionattempt',
            name='ward',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+',
                to='departments.ward'
            ),
        ),

        # Create the index after the citizen column exists.
        migrations.AddIndex(
            model_name='submissionattempt',
            index=models.Index(
                fields=['citizen', 'updated_at'],
                name='attempt_citizen_idx'
            ),
        ),
    ]
