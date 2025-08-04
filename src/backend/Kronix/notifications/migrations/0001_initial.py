# Generated migration for Kronix LIMS NotificationAlert model

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("part", "0999_kronix_custom_fields"),  # Depends on the Part model extensions
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="NotificationAlert",
            fields=[
                (
                    "id",
                    models.AutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "alert_type",
                    models.CharField(
                        choices=[
                            ("low_stock", "Low Stock Alert"),
                            ("old_stock", "Old Stock Alert"),
                            ("system", "System Alert"),
                            ("maintenance", "Maintenance Alert"),
                        ],
                        help_text="Type of notification alert",
                        max_length=20,
                        verbose_name="Alert Type",
                    ),
                ),
                (
                    "message",
                    models.TextField(
                        help_text="Alert message content", verbose_name="Message"
                    ),
                ),
                (
                    "created_date",
                    models.DateTimeField(
                        auto_now_add=True,
                        help_text="When this alert was generated",
                        verbose_name="Created Date",
                    ),
                ),
                (
                    "is_read",
                    models.BooleanField(
                        default=False,
                        help_text="Whether this alert has been acknowledged",
                        verbose_name="Is Read",
                    ),
                ),
                (
                    "severity",
                    models.CharField(
                        choices=[
                            ("low", "Low"),
                            ("medium", "Medium"),
                            ("high", "High"),
                            ("critical", "Critical"),
                        ],
                        default="medium",
                        help_text="Priority level of this alert",
                        max_length=10,
                        verbose_name="Severity",
                    ),
                ),
                (
                    "part",
                    models.ForeignKey(
                        blank=True,
                        help_text="Part related to this alert (optional for system alerts)",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="notification_alerts",
                        to="part.part",
                        verbose_name="Part",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        help_text="Specific user for this alert (None = all users)",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="notification_alerts",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="User",
                    ),
                ),
            ],
            options={
                "verbose_name": "Notification Alert",
                "verbose_name_plural": "Notification Alerts",
                "ordering": ["-created_date", "-severity"],
            },
        ),
        migrations.AddIndex(
            model_name="notificationalert",
            index=models.Index(
                fields=["alert_type", "is_read"],
                name="notifications_notificationalert_alert_type_is_read_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="notificationalert",
            index=models.Index(
                fields=["created_date"],
                name="notifications_notificationalert_created_date_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="notificationalert",
            index=models.Index(
                fields=["part", "alert_type"],
                name="notifications_notificationalert_part_alert_type_idx",
            ),
        ),
    ]
