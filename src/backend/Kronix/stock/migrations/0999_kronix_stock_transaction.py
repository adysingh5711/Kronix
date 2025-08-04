# Generated migration for Kronix LIMS StockTransaction model

from django.conf import settings
from django.db import migrations, models
import django.core.validators
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("part", "0999_kronix_custom_fields"),  # Depends on the Part model extensions
        (
            "stock",
            "0118_stockitem_tags",
        ),  # This should be the latest migration in the stock app
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="StockTransaction",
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
                    "movement_type",
                    models.CharField(
                        choices=[("Inward", "Inward"), ("Outward", "Outward")],
                        help_text="Type of stock movement",
                        max_length=10,
                        verbose_name="Movement Type",
                    ),
                ),
                (
                    "quantity_changed",
                    models.PositiveIntegerField(
                        help_text="Amount of stock moved",
                        validators=[django.core.validators.MinValueValidator(1)],
                        verbose_name="Quantity Changed",
                    ),
                ),
                (
                    "transaction_date",
                    models.DateTimeField(
                        auto_now_add=True,
                        help_text="When this transaction occurred",
                        verbose_name="Transaction Date",
                    ),
                ),
                (
                    "reason_project",
                    models.CharField(
                        blank=True,
                        help_text="Context for this movement (project, reason, etc.)",
                        max_length=255,
                        verbose_name="Reason/Project",
                    ),
                ),
                (
                    "notes",
                    models.TextField(
                        blank=True,
                        help_text="Additional notes about this transaction",
                        verbose_name="Notes",
                    ),
                ),
                (
                    "part",
                    models.ForeignKey(
                        help_text="Part involved in this transaction",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="stock_transactions",
                        to="part.part",
                        verbose_name="Part",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who performed this transaction",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="stock_transactions",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="User",
                    ),
                ),
            ],
            options={
                "verbose_name": "Stock Transaction",
                "verbose_name_plural": "Stock Transactions",
                "ordering": ["-transaction_date"],
            },
        ),
    ]
