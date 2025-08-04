"""Serializers for Kronix LIMS notification system."""

from rest_framework import serializers
from django.contrib.auth.models import User

from Kronix.serializers import KronixModelSerializer
from part.serializers import PartBriefSerializer
from notifications.models import NotificationAlert


class NotificationAlertSerializer(KronixelSerializer):
    """Serializer for NotificationAlert model."""

    part_detail = PartBriefSerializer(source="part", read_only=True)
    user_detail = serializers.SerializerMethodField()
    age_in_days = serializers.ReadOnlyField()
    is_critical = serializers.ReadOnlyField()
    is_part_related = serializers.ReadOnlyField()
    alert_type_display = serializers.CharField(
        source="get_alert_type_display", read_only=True
    )
    severity_display = serializers.CharField(
        source="get_severity_display", read_only=True
    )

    class Meta:
        """Serializer meta options."""

        model = NotificationAlert
        fields = [
            "id",
            "alert_type",
            "alert_type_display",
            "severity",
            "severity_display",
            "message",
            "created_date",
            "is_read",
            "part",
            "part_detail",
            "user",
            "user_detail",
            "age_in_days",
            "is_critical",
            "is_part_related",
        ]
        read_only_fields = [
            "id",
            "created_date",
            "age_in_days",
            "is_critical",
            "is_part_related",
        ]

    def get_user_detail(self, obj):
        """Get user details if user is specified."""
        if obj.user:
            return {
                "id": obj.user.id,
                "username": obj.user.username,
                "first_name": obj.user.first_name,
                "last_name": obj.user.last_name,
                "email": obj.user.email,
            }
        return None


class NotificationAlertBriefSerializer(KronixelSerializer):
    """Brief serializer for NotificationAlert model (for lists and summaries)."""

    alert_type_display = serializers.CharField(
        source="get_alert_type_display", read_only=True
    )
    severity_display = serializers.CharField(
        source="get_severity_display", read_only=True
    )
    part_name = serializers.CharField(source="part.name", read_only=True)

    class Meta:
        """Serializer meta options."""

        model = NotificationAlert
        fields = [
            "id",
            "alert_type",
            "alert_type_display",
            "severity",
            "severity_display",
            "message",
            "created_date",
            "is_read",
            "part",
            "part_name",
            "user",
        ]


class NotificationStatsSerializer(serializers.Serializer):
    """Serializer for notification statistics."""

    timestamp = serializers.DateTimeField(read_only=True)
    total_alerts = serializers.IntegerField(read_only=True)
    unread_alerts = serializers.IntegerField(read_only=True)
    recent_alerts = serializers.IntegerField(read_only=True)
    alerts_by_type = serializers.DictField(read_only=True)
    alerts_by_severity = serializers.DictField(read_only=True)


class DashboardMetricsSerializer(serializers.Serializer):
    """Serializer for dashboard metrics data."""

    timestamp = serializers.DateTimeField(read_only=True)
    monthly_inward = serializers.ListField(
        child=serializers.DictField(),
        read_only=True,
        help_text="Monthly inward transaction data",
    )
    monthly_outward = serializers.ListField(
        child=serializers.DictField(),
        read_only=True,
        help_text="Monthly outward transaction data",
    )
    low_stock_items = serializers.ListField(
        child=serializers.DictField(),
        read_only=True,
        help_text="Parts with critically low stock",
    )
    old_stock_items = serializers.ListField(
        child=serializers.DictField(),
        read_only=True,
        help_text="Parts with old inventory (no movement in 90+ days)",
    )
    summary_stats = serializers.DictField(
        read_only=True, help_text="Summary statistics"
    )


class StockTransactionSummarySerializer(serializers.Serializer):
    """Serializer for stock transaction summary data."""

    month = serializers.CharField(read_only=True)
    year = serializers.IntegerField(read_only=True)
    inward_count = serializers.IntegerField(read_only=True)
    inward_quantity = serializers.IntegerField(read_only=True)
    outward_count = serializers.IntegerField(read_only=True)
    outward_quantity = serializers.IntegerField(read_only=True)
    net_change = serializers.IntegerField(read_only=True)


class LowStockItemSerializer(serializers.Serializer):
    """Serializer for low stock item data."""

    part_id = serializers.IntegerField(read_only=True)
    part_name = serializers.CharField(read_only=True)
    part_description = serializers.CharField(read_only=True)
    part_ipn = serializers.CharField(read_only=True)
    current_stock = serializers.IntegerField(read_only=True)
    critical_threshold = serializers.IntegerField(read_only=True)
    stock_deficit = serializers.IntegerField(read_only=True)
    category_name = serializers.CharField(read_only=True)
    datasheet_link = serializers.URLField(read_only=True)


class OldStockItemSerializer(serializers.Serializer):
    """Serializer for old stock item data."""

    part_id = serializers.IntegerField(read_only=True)
    part_name = serializers.CharField(read_only=True)
    part_description = serializers.CharField(read_only=True)
    part_ipn = serializers.CharField(read_only=True)
    current_stock = serializers.IntegerField(read_only=True)
    last_outward_date = serializers.DateTimeField(read_only=True)
    days_since_movement = serializers.IntegerField(read_only=True)
    category_name = serializers.CharField(read_only=True)
    datasheet_link = serializers.URLField(read_only=True)


class MarkNotificationReadSerializer(serializers.Serializer):
    """Serializer for marking notifications as read."""

    notification_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="List of notification IDs to mark as read",
    )

    def validate_notification_ids(self, value):
        """Validate that all notification IDs exist."""
        if not value:
            raise serializers.ValidationError(
                "At least one notification ID is required"
            )

        # Check that all IDs exist
        existing_ids = set(
            NotificationAlert.objects.filter(id__in=value).values_list("id", flat=True)
        )
        provided_ids = set(value)

        missing_ids = provided_ids - existing_ids
        if missing_ids:
            raise serializers.ValidationError(
                f"Notification IDs not found: {list(missing_ids)}"
            )

        return value
