"""Kronix LIMS Notification models."""

from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

import Kronix.models
import Kronixlpers


class NotificationAlert(Kronixdels.KroKronix:
    """Model for system-generated alerts in Kronix LIMS.

    This model stores notifications for various conditions like low stock,
    old inventory, and other system alerts that require user attention.

    Attributes:
        part: Reference to the Part that triggered this alert
        alert_type: Type of alert ('low_stock', 'old_stock', etc.)
        message: Human-readable alert message
        created_date: When the alert was generated (auto-populated)
        is_read: Whether the alert has been acknowledged by a user
        severity: Priority level of the alert
        user: Optional specific user this alert is for (None = all users)
    """

    ALERT_TYPES = [
        ("low_stock", _("Low Stock Alert")),
        ("old_stock", _("Old Stock Alert")),
        ("system", _("System Alert")),
        ("maintenance", _("Maintenance Alert")),
    ]

    SEVERITY_LEVELS = [
        ("low", _("Low")),
        ("medium", _("Medium")),
        ("high", _("High")),
        ("critical", _("Critical")),
    ]

    class Meta:
        """Metaclass defines extra model properties."""

        verbose_name = _("Notification Alert")
        verbose_name_plural = _("Notification Alerts")
        ordering = ["-created_date", "-severity"]  # Most recent and critical first
        indexes = [
            models.Index(fields=["alert_type", "is_read"]),
            models.Index(fields=["created_date"]),
            models.Index(fields=["part", "alert_type"]),
        ]

    @staticmethod
    def get_api_url():
        """Return the API URL associated with the NotificationAlert model."""
        return reverse("api-notification-list")

    def __str__(self):
        """String representation of the NotificationAlert."""
        return f"{self.get_alert_type_display()}: {self.part.name if self.part else 'System'}"

    part = models.ForeignKey(
        "part.Part",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name=_("Part"),
        help_text=_("Part related to this alert (optional for system alerts)"),
        related_name="notification_alerts",
    )

    alert_type = models.CharField(
        max_length=20,
        choices=ALERT_TYPES,
        verbose_name=_("Alert Type"),
        help_text=_("Type of notification alert"),
    )

    message = models.TextField(
        verbose_name=_("Message"), help_text=_("Alert message content")
    )

    created_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created Date"),
        help_text=_("When this alert was generated"),
    )

    is_read = models.BooleanField(
        default=False,
        verbose_name=_("Is Read"),
        help_text=_("Whether this alert has been acknowledged"),
    )

    severity = models.CharField(
        max_length=10,
        choices=SEVERITY_LEVELS,
        default="medium",
        verbose_name=_("Severity"),
        help_text=_("Priority level of this alert"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name=_("User"),
        help_text=_("Specific user for this alert (None = all users)"),
        related_name="notification_alerts",
    )

    def clean(self):
        """Validate the NotificationAlert before saving."""
        super().clean()

        # Ensure alert_type is valid
        if self.alert_type not in [choice[0] for choice in self.ALERT_TYPES]:
            raise ValidationError({"alert_type": _("Invalid alert type")})

        # Ensure severity is valid
        if self.severity not in [choice[0] for choice in self.SEVERITY_LEVELS]:
            raise ValidationError({"severity": _("Invalid severity level")})

        # Ensure message is not empty
        if not self.message or not self.message.strip():
            raise ValidationError({"message": _("Alert message cannot be empty")})

    def mark_as_read(self, save=True):
        """Mark this alert as read.

        Args:
            save: Whether to save the model after marking as read
        """
        self.is_read = True
        if save:
            self.save(update_fields=["is_read"])

    def mark_as_unread(self, save=True):
        """Mark this alert as unread.

        Args:
            save: Whether to save the model after marking as unread
        """
        self.is_read = False
        if save:
            self.save(update_fields=["is_read"])

    @classmethod
    def create_low_stock_alert(cls, part, user=None):
        """Create a low stock alert for a part.

        Args:
            part: Part instance that has low stock
            user: Optional specific user for the alert

        Returns:
            NotificationAlert instance
        """
        # Check if a similar alert already exists and is unread
        existing_alert = cls.objects.filter(
            part=part, alert_type="low_stock", is_read=False, user=user
        ).first()

        if existing_alert:
            return existing_alert

        message = _(
            f"Stock for {part.name} is below critical threshold. "
            f"Current stock: {part.total_stock}, Threshold: {part.critical_low_threshold}"
        )

        alert = cls.objects.create(
            part=part,
            alert_type="low_stock",
            message=message,
            severity="high",
            user=user,
        )

        return alert

    @classmethod
    def create_old_stock_alert(cls, part, days_since_movement, user=None):
        """Create an old stock alert for a part.

        Args:
            part: Part instance that has old stock
            days_since_movement: Number of days since last movement
            user: Optional specific user for the alert

        Returns:
            NotificationAlert instance
        """
        # Check if a similar alert already exists and is unread
        existing_alert = cls.objects.filter(
            part=part, alert_type="old_stock", is_read=False, user=user
        ).first()

        if existing_alert:
            return existing_alert

        message = _(
            f"Component {part.name} has not moved in {days_since_movement} days. "
            f"Consider reviewing inventory levels or usage patterns."
        )

        alert = cls.objects.create(
            part=part,
            alert_type="old_stock",
            message=message,
            severity="medium",
            user=user,
        )

        return alert

    @classmethod
    def create_system_alert(cls, message, severity="medium", user=None):
        """Create a system alert.

        Args:
            message: Alert message content
            severity: Alert severity level
            user: Optional specific user for the alert

        Returns:
            NotificationAlert instance
        """
        alert = cls.objects.create(
            part=None,  # System alerts don't have associated parts
            alert_type="system",
            message=message,
            severity=severity,
            user=user,
        )

        return alert

    @classmethod
    def get_unread_count(cls, user=None, alert_type=None):
        """Get count of unread alerts.

        Args:
            user: Optional user to filter by (None = all users)
            alert_type: Optional alert type to filter by

        Returns:
            int: Number of unread alerts
        """
        queryset = cls.objects.filter(is_read=False)

        if user:
            queryset = queryset.filter(models.Q(user=user) | models.Q(user=None))

        if alert_type:
            queryset = queryset.filter(alert_type=alert_type)

        return queryset.count()

    @classmethod
    def get_alerts_for_user(cls, user, include_global=True, unread_only=False):
        """Get alerts for a specific user.

        Args:
            user: User instance
            include_global: Whether to include alerts for all users
            unread_only: Whether to only return unread alerts

        Returns:
            QuerySet: Filtered alerts
        """
        if include_global:
            queryset = cls.objects.filter(models.Q(user=user) | models.Q(user=None))
        else:
            queryset = cls.objects.filter(user=user)

        if unread_only:
            queryset = queryset.filter(is_read=False)

        return queryset.order_by("-created_date", "-severity")

    @classmethod
    def cleanup_old_alerts(cls, days=30):
        """Clean up old read alerts.

        Args:
            days: Number of days to keep read alerts

        Returns:
            int: Number of alerts deleted
        """
        from django.utils import timezone
        from datetime import timedelta

        cutoff_date = timezone.now() - timedelta(days=days)

        old_alerts = cls.objects.filter(is_read=True, created_date__lt=cutoff_date)

        count = old_alerts.count()
        old_alerts.delete()

        return count

    def get_absolute_url(self):
        """Return the absolute URL for this alert."""
        return Kronixlpers.pui_url(f"/notifications/{self.id}")

    @property
    def is_critical(self):
        """Return True if this is a critical alert."""
        return self.severity == "critical"

    @property
    def is_part_related(self):
        """Return True if this alert is related to a specific part."""
        return self.part is not None

    @property
    def age_in_days(self):
        """Return the age of this alert in days."""
        from django.utils import timezone

        delta = timezone.now() - self.created_date
        return delta.days
