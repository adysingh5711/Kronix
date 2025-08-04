"""
Database migration to add performance indexes for Kronix LIMS customization.
This migration adds indexes for frequently queried fields to improve performance.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    """Migration to add performance indexes."""

    dependencies = [
        ("part", "0998_kronix_custom_fields"),  # Adjust based on actual last migration
    ]

    operations = [
        # Add index for critical_low_threshold field (used in low stock queries)
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS part_part_critical_low_threshold_idx ON part_part (critical_low_threshold);",
            reverse_sql="DROP INDEX IF EXISTS part_part_critical_low_threshold_idx;",
        ),
        # Add index for last_outward_date field (used in old stock queries)
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS part_part_last_outward_date_idx ON part_part (last_outward_date);",
            reverse_sql="DROP INDEX IF EXISTS part_part_last_outward_date_idx;",
        ),
        # Add composite index for active parts with stock above zero
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS part_part_active_stock_idx ON part_part (active, total_stock) WHERE active = true AND total_stock > 0;",
            reverse_sql="DROP INDEX IF EXISTS part_part_active_stock_idx;",
        ),
        # Add composite index for low stock detection
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS part_part_low_stock_idx ON part_part (active, critical_low_threshold, total_stock) WHERE active = true AND critical_low_threshold > 0;",
            reverse_sql="DROP INDEX IF EXISTS part_part_low_stock_idx;",
        ),
        # Add index for StockTransaction part_id and transaction_date (for monthly queries)
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS stock_stocktransaction_part_date_idx ON stock_stocktransaction (part_id, transaction_date);",
            reverse_sql="DROP INDEX IF EXISTS stock_stocktransaction_part_date_idx;",
        ),
        # Add index for StockTransaction movement_type and transaction_date
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS stock_stocktransaction_type_date_idx ON stock_stocktransaction (movement_type, transaction_date);",
            reverse_sql="DROP INDEX IF EXISTS stock_stocktransaction_type_date_idx;",
        ),
        # Add composite index for transaction queries by date range
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS stock_stocktransaction_date_type_idx ON stock_stocktransaction (transaction_date DESC, movement_type);",
            reverse_sql="DROP INDEX IF EXISTS stock_stocktransaction_date_type_idx;",
        ),
        # Add index for NotificationAlert filtering
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS notifications_notificationalert_type_read_idx ON notifications_notificationalert (alert_type, is_read);",
            reverse_sql="DROP INDEX IF EXISTS notifications_notificationalert_type_read_idx;",
        ),
        # Add index for NotificationAlert user filtering
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS notifications_notificationalert_user_read_idx ON notifications_notificationalert (user_id, is_read) WHERE user_id IS NOT NULL;",
            reverse_sql="DROP INDEX IF EXISTS notifications_notificationalert_user_read_idx;",
        ),
        # Add index for NotificationAlert created_date (for cleanup and recent queries)
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS notifications_notificationalert_created_date_idx ON notifications_notificationalert (created_date DESC);",
            reverse_sql="DROP INDEX IF EXISTS notifications_notificationalert_created_date_idx;",
        ),
    ]
