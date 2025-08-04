# Generated migration for Kronix LIMS custom fields

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        (
            "part",
            "0118_part_tags",
        ),  # This should be the latest migration in the part app
    ]

    operations = [
        migrations.AddField(
            model_name="part",
            name="datasheet_link",
            field=models.URLField(
                help_text="URL to component datasheet (required for Kronix LIMS)",
                max_length=500,
                verbose_name="Datasheet Link",
                default="https://example.com/datasheet.pdf",  # Temporary default for existing parts
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="part",
            name="critical_low_threshold",
            field=models.PositiveIntegerField(
                default=0,
                help_text="Alert when stock falls below this level",
                validators=[django.core.validators.MinValueValidator(0)],
                verbose_name="Critical Low Threshold",
            ),
        ),
        migrations.AddField(
            model_name="part",
            name="last_outward_date",
            field=models.DateTimeField(
                blank=True,
                help_text="Automatically updated when outward stock movements occur",
                null=True,
                verbose_name="Last Outward Movement",
            ),
        ),
    ]
