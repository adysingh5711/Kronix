"""Unit tests for Kronix LIMS notification models."""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

from part.models import Part, PartCategory
from notifications.models import NotificationAlert


class NotificationAlertModelTest(TestCase):
    """Test cases for NotificationAlert model."""

    def setUp(self):
        """Set up test data."""
        self.category = PartCategory.objects.create(
            name="Electronics", description="Electronic components"
        )

        self.part = Part.objects.create(
            name="Test Resistor",
            description="10K Ohm resistor for testing",
            category=self.category,
            datasheet_link="https://example.com/resistor.pdf",
            critical_low_threshold=50,
        )

        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123"
        )

    def test_create_basic_alert(self):
        """Test creating a basic notification alert."""
        alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Test alert message",
            severity="high",
        )

        self.assertEqual(alert.part, self.part)
        self.assertEqual(alert.alert_type, "low_stock")
        self.assertEqual(alert.message, "Test alert message")
        self.assertEqual(alert.severity, "high")
        self.assertFalse(alert.is_read)
        self.assertIsNone(alert.user)
        self.assertIsNotNone(alert.created_date)

    def test_create_user_specific_alert(self):
        """Test creating an alert for a specific user."""
        alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="old_stock",
            message="User-specific alert",
            severity="medium",
            user=self.user,
        )

        self.assertEqual(alert.user, self.user)
        self.assertEqual(alert.alert_type, "old_stock")

    def test_create_system_alert(self):
        """Test creating a system alert without a part."""
        alert = NotificationAlert.objects.create(
            part=None,
            alert_type="system",
            message="System maintenance scheduled",
            severity="critical",
        )

        self.assertIsNone(alert.part)
        self.assertEqual(alert.alert_type, "system")
        self.assertEqual(alert.severity, "critical")

    def test_alert_type_validation(self):
        """Test that invalid alert types are rejected."""
        alert = NotificationAlert(
            part=self.part,
            alert_type="invalid_type",
            message="Test message",
            severity="medium",
        )

        with self.assertRaises(ValidationError):
            alert.full_clean()

    def test_severity_validation(self):
        """Test that invalid severity levels are rejected."""
        alert = NotificationAlert(
            part=self.part,
            alert_type="low_stock",
            message="Test message",
            severity="invalid_severity",
        )

        with self.assertRaises(ValidationError):
            alert.full_clean()

    def test_empty_message_validation(self):
        """Test that empty messages are rejected."""
        alert = NotificationAlert(
            part=self.part, alert_type="low_stock", message="", severity="medium"
        )

        with self.assertRaises(ValidationError):
            alert.full_clean()

    def test_whitespace_message_validation(self):
        """Test that whitespace-only messages are rejected."""
        alert = NotificationAlert(
            part=self.part, alert_type="low_stock", message="   ", severity="medium"
        )

        with self.assertRaises(ValidationError):
            alert.full_clean()

    def test_mark_as_read(self):
        """Test marking an alert as read."""
        alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Test alert",
            severity="high",
        )

        self.assertFalse(alert.is_read)

        alert.mark_as_read()

        self.assertTrue(alert.is_read)

        # Verify it was saved to database
        alert.refresh_from_db()
        self.assertTrue(alert.is_read)

    def test_mark_as_unread(self):
        """Test marking an alert as unread."""
        alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Test alert",
            severity="high",
            is_read=True,
        )

        self.assertTrue(alert.is_read)

        alert.mark_as_unread()

        self.assertFalse(alert.is_read)

        # Verify it was saved to database
        alert.refresh_from_db()
        self.assertFalse(alert.is_read)

    def test_create_low_stock_alert_class_method(self):
        """Test the create_low_stock_alert class method."""
        # Set up part with low stock
        self.part.critical_low_threshold = 100
        self.part.save()

        alert = NotificationAlert.create_low_stock_alert(self.part)

        self.assertEqual(alert.part, self.part)
        self.assertEqual(alert.alert_type, "low_stock")
        self.assertEqual(alert.severity, "high")
        self.assertFalse(alert.is_read)
        self.assertIn(self.part.name, alert.message)
        self.assertIn("critical threshold", alert.message)

    def test_create_low_stock_alert_prevents_duplicates(self):
        """Test that duplicate low stock alerts are not created."""
        # Create first alert
        alert1 = NotificationAlert.create_low_stock_alert(self.part)

        # Try to create another alert for the same part
        alert2 = NotificationAlert.create_low_stock_alert(self.part)

        # Should return the same alert
        self.assertEqual(alert1.id, alert2.id)

        # Should only have one alert in database
        self.assertEqual(
            NotificationAlert.objects.filter(
                part=self.part, alert_type="low_stock", is_read=False
            ).count(),
            1,
        )

    def test_create_old_stock_alert_class_method(self):
        """Test the create_old_stock_alert class method."""
        days_since_movement = 120

        alert = NotificationAlert.create_old_stock_alert(self.part, days_since_movement)

        self.assertEqual(alert.part, self.part)
        self.assertEqual(alert.alert_type, "old_stock")
        self.assertEqual(alert.severity, "medium")
        self.assertFalse(alert.is_read)
        self.assertIn(self.part.name, alert.message)
        self.assertIn(str(days_since_movement), alert.message)

    def test_create_old_stock_alert_prevents_duplicates(self):
        """Test that duplicate old stock alerts are not created."""
        # Create first alert
        alert1 = NotificationAlert.create_old_stock_alert(self.part, 120)

        # Try to create another alert for the same part
        alert2 = NotificationAlert.create_old_stock_alert(self.part, 125)

        # Should return the same alert
        self.assertEqual(alert1.id, alert2.id)

    def test_create_system_alert_class_method(self):
        """Test the create_system_alert class method."""
        message = "System maintenance scheduled for tonight"

        alert = NotificationAlert.create_system_alert(
            message=message, severity="critical"
        )

        self.assertIsNone(alert.part)
        self.assertEqual(alert.alert_type, "system")
        self.assertEqual(alert.message, message)
        self.assertEqual(alert.severity, "critical")
        self.assertFalse(alert.is_read)

    def test_get_unread_count(self):
        """Test getting count of unread alerts."""
        # Create some alerts
        NotificationAlert.objects.create(
            part=self.part, alert_type="low_stock", message="Alert 1", is_read=False
        )

        NotificationAlert.objects.create(
            part=self.part, alert_type="old_stock", message="Alert 2", is_read=True
        )

        NotificationAlert.objects.create(
            part=self.part, alert_type="low_stock", message="Alert 3", is_read=False
        )

        # Test total unread count
        self.assertEqual(NotificationAlert.get_unread_count(), 2)

        # Test unread count by type
        self.assertEqual(NotificationAlert.get_unread_count(alert_type="low_stock"), 2)
        self.assertEqual(NotificationAlert.get_unread_count(alert_type="old_stock"), 0)

    def test_get_alerts_for_user(self):
        """Test getting alerts for a specific user."""
        # Create alerts for specific user
        user_alert = NotificationAlert.objects.create(
            part=self.part, alert_type="low_stock", message="User alert", user=self.user
        )

        # Create global alert
        global_alert = NotificationAlert.objects.create(
            part=self.part, alert_type="old_stock", message="Global alert", user=None
        )

        # Create alert for different user
        other_user = User.objects.create_user("otheruser", "other@test.com")
        other_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="system",
            message="Other user alert",
            user=other_user,
        )

        # Test getting alerts for user (including global)
        user_alerts = NotificationAlert.get_alerts_for_user(
            self.user, include_global=True
        )
        self.assertEqual(user_alerts.count(), 2)
        self.assertIn(user_alert, user_alerts)
        self.assertIn(global_alert, user_alerts)
        self.assertNotIn(other_alert, user_alerts)

        # Test getting alerts for user (excluding global)
        user_only_alerts = NotificationAlert.get_alerts_for_user(
            self.user, include_global=False
        )
        self.assertEqual(user_only_alerts.count(), 1)
        self.assertIn(user_alert, user_only_alerts)

    def test_cleanup_old_alerts(self):
        """Test cleaning up old read alerts."""
        # Create old read alert
        old_date = timezone.now() - timedelta(days=40)
        old_alert = NotificationAlert.objects.create(
            part=self.part, alert_type="low_stock", message="Old alert", is_read=True
        )
        # Manually set the created_date to simulate old alert
        NotificationAlert.objects.filter(id=old_alert.id).update(created_date=old_date)

        # Create recent read alert
        recent_alert = NotificationAlert.objects.create(
            part=self.part, alert_type="old_stock", message="Recent alert", is_read=True
        )

        # Create old unread alert (should not be deleted)
        old_unread_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="system",
            message="Old unread alert",
            is_read=False,
        )
        NotificationAlert.objects.filter(id=old_unread_alert.id).update(
            created_date=old_date
        )

        # Clean up alerts older than 30 days
        deleted_count = NotificationAlert.cleanup_old_alerts(30)

        self.assertEqual(deleted_count, 1)

        # Verify correct alerts were deleted/kept
        self.assertFalse(NotificationAlert.objects.filter(id=old_alert.id).exists())
        self.assertTrue(NotificationAlert.objects.filter(id=recent_alert.id).exists())
        self.assertTrue(
            NotificationAlert.objects.filter(id=old_unread_alert.id).exists()
        )

    def test_string_representation(self):
        """Test the string representation of NotificationAlert."""
        alert = NotificationAlert.objects.create(
            part=self.part, alert_type="low_stock", message="Test alert"
        )

        expected_str = f"Low Stock Alert: {self.part.name}"
        self.assertEqual(str(alert), expected_str)

    def test_system_alert_string_representation(self):
        """Test string representation for system alerts."""
        alert = NotificationAlert.objects.create(
            part=None, alert_type="system", message="System alert"
        )

        expected_str = "System Alert: System"
        self.assertEqual(str(alert), expected_str)

    def test_properties(self):
        """Test model properties."""
        # Test critical alert
        critical_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Critical alert",
            severity="critical",
        )

        self.assertTrue(critical_alert.is_critical)
        self.assertTrue(critical_alert.is_part_related)

        # Test non-critical system alert
        system_alert = NotificationAlert.objects.create(
            part=None, alert_type="system", message="System alert", severity="medium"
        )

        self.assertFalse(system_alert.is_critical)
        self.assertFalse(system_alert.is_part_related)

    def test_age_in_days_property(self):
        """Test the age_in_days property."""
        alert = NotificationAlert.objects.create(
            part=self.part, alert_type="low_stock", message="Test alert"
        )

        # Should be 0 days old (created today)
        self.assertEqual(alert.age_in_days, 0)

    def test_alert_ordering(self):
        """Test that alerts are ordered correctly."""
        # Create alerts with different dates and severities
        old_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Old alert",
            severity="medium",
        )

        critical_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="system",
            message="Critical alert",
            severity="critical",
        )

        # Get all alerts (should be ordered by date desc, then severity desc)
        alerts = list(NotificationAlert.objects.all())

        # Critical alert should come first (more recent and higher severity)
        self.assertEqual(alerts[0], critical_alert)
        self.assertEqual(alerts[1], old_alert)
