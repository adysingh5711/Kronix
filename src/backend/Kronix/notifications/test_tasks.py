"""Unit tests for Kronix LIMS notification background tasks."""

from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation
from notifications.models import NotificationAlert
from notifications.tasks import (
    check_low_stock_alerts,
    check_old_stock_alerts,
    cleanup_old_notifications,
    run_all_notification_checks,
    get_notification_statistics,
)


class NotificationTasksTest(TestCase):
    """Test cases for notification background tasks."""

    def setUp(self):
        """Set up test data."""
        self.category = PartCategory.objects.create(
            name="Electronics", description="Electronic components"
        )

        self.location = StockLocation.objects.create(
            name="Test Location", description="Location for testing"
        )

        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123"
        )

    def create_part_with_stock(
        self, name, threshold, stock_quantity, last_outward_days_ago=None
    ):
        """Helper method to create a part with stock."""
        part = Part.objects.create(
            name=name,
            description=f"{name} for testing",
            category=self.category,
            datasheet_link=f"https://example.com/{name.lower()}.pdf",
            critical_low_threshold=threshold,
        )

        # Set last_outward_date if specified
        if last_outward_days_ago is not None:
            part.last_outward_date = timezone.now() - timedelta(
                days=last_outward_days_ago
            )
            part.save()

        # Create stock item
        StockItem.objects.create(
            part=part, quantity=stock_quantity, location=self.location
        )

        return part

    def test_check_low_stock_alerts_creates_alerts(self):
        """Test that low stock check creates alerts for parts below threshold."""
        # Create parts with different stock levels
        low_stock_part = self.create_part_with_stock("Low Stock Part", 100, 50)
        normal_stock_part = self.create_part_with_stock("Normal Stock Part", 100, 150)
        zero_threshold_part = self.create_part_with_stock("Zero Threshold Part", 0, 10)

        initial_alert_count = NotificationAlert.objects.count()

        # Run the low stock check
        result = check_low_stock_alerts()

        # Verify results
        self.assertEqual(result["alerts_created"], 1)
        self.assertEqual(result["parts_checked"], 1)
        self.assertEqual(result["task"], "low_stock_check")

        # Verify alert was created for low stock part
        alert = NotificationAlert.objects.get(
            part=low_stock_part, alert_type="low_stock"
        )
        self.assertFalse(alert.is_read)
        self.assertEqual(alert.severity, "high")
        self.assertIn(low_stock_part.name, alert.message)

        # Verify no alerts for other parts
        self.assertFalse(
            NotificationAlert.objects.filter(
                part=normal_stock_part, alert_type="low_stock"
            ).exists()
        )

        self.assertFalse(
            NotificationAlert.objects.filter(
                part=zero_threshold_part, alert_type="low_stock"
            ).exists()
        )

    def test_check_low_stock_alerts_prevents_duplicates(self):
        """Test that duplicate low stock alerts are not created."""
        low_stock_part = self.create_part_with_stock("Low Stock Part", 100, 50)

        # Create existing unread alert
        existing_alert = NotificationAlert.objects.create(
            part=low_stock_part,
            alert_type="low_stock",
            message="Existing alert",
            is_read=False,
        )

        initial_alert_count = NotificationAlert.objects.count()

        # Run the low stock check
        result = check_low_stock_alerts()

        # Should not create new alert
        self.assertEqual(result["alerts_created"], 0)
        self.assertEqual(NotificationAlert.objects.count(), initial_alert_count)

    def test_check_low_stock_alerts_creates_after_read(self):
        """Test that new alerts are created after existing ones are read."""
        low_stock_part = self.create_part_with_stock("Low Stock Part", 100, 50)

        # Create existing read alert
        existing_alert = NotificationAlert.objects.create(
            part=low_stock_part,
            alert_type="low_stock",
            message="Old alert",
            is_read=True,
        )

        # Run the low stock check
        result = check_low_stock_alerts()

        # Should create new alert since existing one is read
        self.assertEqual(result["alerts_created"], 1)

        # Should have two alerts now
        self.assertEqual(
            NotificationAlert.objects.filter(
                part=low_stock_part, alert_type="low_stock"
            ).count(),
            2,
        )

    def test_check_old_stock_alerts_with_last_outward_date(self):
        """Test old stock check for parts with last_outward_date."""
        # Create parts with different last outward dates
        old_stock_part = self.create_part_with_stock(
            "Old Stock Part", 50, 100, 120
        )  # 120 days ago
        recent_stock_part = self.create_part_with_stock(
            "Recent Stock Part", 50, 100, 30
        )  # 30 days ago

        # Run the old stock check
        result = check_old_stock_alerts()

        # Verify results
        self.assertEqual(result["alerts_created"], 1)
        self.assertEqual(result["parts_checked"], 1)
        self.assertEqual(result["task"], "old_stock_check")

        # Verify alert was created for old stock part
        alert = NotificationAlert.objects.get(
            part=old_stock_part, alert_type="old_stock"
        )
        self.assertFalse(alert.is_read)
        self.assertEqual(alert.severity, "medium")
        self.assertIn(old_stock_part.name, alert.message)
        self.assertIn("120", alert.message)

        # Verify no alert for recent stock part
        self.assertFalse(
            NotificationAlert.objects.filter(
                part=recent_stock_part, alert_type="old_stock"
            ).exists()
        )

    def test_check_old_stock_alerts_with_creation_date(self):
        """Test old stock check for parts without last_outward_date."""
        # Create part without last_outward_date (will use creation_date)
        old_part = self.create_part_with_stock("Old Part", 50, 100)

        # Manually set creation_date to be old
        old_date = timezone.now().date() - timedelta(days=120)
        Part.objects.filter(id=old_part.id).update(creation_date=old_date)

        # Run the old stock check
        result = check_old_stock_alerts()

        # Verify alert was created
        self.assertEqual(result["alerts_created"], 1)

        alert = NotificationAlert.objects.get(part=old_part, alert_type="old_stock")
        self.assertIn("120", alert.message)

    def test_check_old_stock_alerts_ignores_zero_stock(self):
        """Test that old stock check ignores parts with zero stock."""
        # Create part with zero stock
        zero_stock_part = self.create_part_with_stock("Zero Stock Part", 50, 0, 120)

        # Run the old stock check
        result = check_old_stock_alerts()

        # Should not create alert for zero stock part
        self.assertEqual(result["alerts_created"], 0)
        self.assertFalse(
            NotificationAlert.objects.filter(
                part=zero_stock_part, alert_type="old_stock"
            ).exists()
        )

    def test_check_old_stock_alerts_ignores_inactive_parts(self):
        """Test that old stock check ignores inactive parts."""
        # Create inactive part
        inactive_part = self.create_part_with_stock("Inactive Part", 50, 100, 120)
        inactive_part.active = False
        inactive_part.save()

        # Run the old stock check
        result = check_old_stock_alerts()

        # Should not create alert for inactive part
        self.assertEqual(result["alerts_created"], 0)

    def test_cleanup_old_notifications(self):
        """Test cleaning up old read notifications."""
        # Create old read notification
        old_date = timezone.now() - timedelta(days=40)
        old_alert = NotificationAlert.objects.create(
            alert_type="system", message="Old alert", is_read=True
        )
        NotificationAlert.objects.filter(id=old_alert.id).update(created_date=old_date)

        # Create recent read notification
        recent_alert = NotificationAlert.objects.create(
            alert_type="system", message="Recent alert", is_read=True
        )

        # Create old unread notification (should not be deleted)
        old_unread_alert = NotificationAlert.objects.create(
            alert_type="system", message="Old unread alert", is_read=False
        )
        NotificationAlert.objects.filter(id=old_unread_alert.id).update(
            created_date=old_date
        )

        # Run cleanup
        result = cleanup_old_notifications(30)

        # Verify results
        self.assertEqual(result["deleted_count"], 1)
        self.assertEqual(result["days"], 30)
        self.assertEqual(result["task"], "notification_cleanup")

        # Verify correct alerts were deleted/kept
        self.assertFalse(NotificationAlert.objects.filter(id=old_alert.id).exists())
        self.assertTrue(NotificationAlert.objects.filter(id=recent_alert.id).exists())
        self.assertTrue(
            NotificationAlert.objects.filter(id=old_unread_alert.id).exists()
        )

    def test_run_all_notification_checks(self):
        """Test running all notification checks together."""
        # Create test data
        low_stock_part = self.create_part_with_stock("Low Stock Part", 100, 50)
        old_stock_part = self.create_part_with_stock("Old Stock Part", 50, 100, 120)

        # Create old read notification for cleanup
        old_date = timezone.now() - timedelta(days=40)
        old_alert = NotificationAlert.objects.create(
            alert_type="system", message="Old alert", is_read=True
        )
        NotificationAlert.objects.filter(id=old_alert.id).update(created_date=old_date)

        # Run all checks
        result = run_all_notification_checks()

        # Verify structure
        self.assertIn("timestamp", result)
        self.assertIn("tasks", result)
        self.assertIn("summary", result)
        self.assertEqual(len(result["tasks"]), 3)

        # Verify summary
        summary = result["summary"]
        self.assertEqual(summary["total_alerts_created"], 2)  # low stock + old stock
        self.assertEqual(summary["total_parts_checked"], 2)
        self.assertEqual(summary["notifications_cleaned"], 1)

        # Verify individual task results
        tasks = result["tasks"]
        low_stock_task = next(t for t in tasks if t["task"] == "low_stock_check")
        old_stock_task = next(t for t in tasks if t["task"] == "old_stock_check")
        cleanup_task = next(t for t in tasks if t["task"] == "notification_cleanup")

        self.assertEqual(low_stock_task["alerts_created"], 1)
        self.assertEqual(old_stock_task["alerts_created"], 1)
        self.assertEqual(cleanup_task["deleted_count"], 1)

    def test_get_notification_statistics(self):
        """Test getting notification statistics."""
        # Create various notifications
        NotificationAlert.objects.create(
            alert_type="low_stock",
            message="Low stock alert",
            severity="high",
            is_read=False,
        )

        NotificationAlert.objects.create(
            alert_type="old_stock",
            message="Old stock alert",
            severity="medium",
            is_read=True,
        )

        NotificationAlert.objects.create(
            alert_type="system",
            message="System alert",
            severity="critical",
            is_read=False,
        )

        # Get statistics
        stats = get_notification_statistics()

        # Verify structure
        self.assertIn("timestamp", stats)
        self.assertIn("total_alerts", stats)
        self.assertIn("unread_alerts", stats)
        self.assertIn("alerts_by_type", stats)
        self.assertIn("alerts_by_severity", stats)
        self.assertIn("recent_alerts", stats)

        # Verify counts
        self.assertEqual(stats["total_alerts"], 3)
        self.assertEqual(stats["unread_alerts"], 2)

        # Verify type breakdown
        self.assertEqual(stats["alerts_by_type"]["low_stock"]["total"], 1)
        self.assertEqual(stats["alerts_by_type"]["low_stock"]["unread"], 1)
        self.assertEqual(stats["alerts_by_type"]["old_stock"]["total"], 1)
        self.assertEqual(stats["alerts_by_type"]["old_stock"]["unread"], 0)
        self.assertEqual(stats["alerts_by_type"]["system"]["total"], 1)
        self.assertEqual(stats["alerts_by_type"]["system"]["unread"], 1)

        # Verify severity breakdown
        self.assertEqual(stats["alerts_by_severity"]["high"]["total"], 1)
        self.assertEqual(stats["alerts_by_severity"]["high"]["unread"], 1)
        self.assertEqual(stats["alerts_by_severity"]["medium"]["total"], 1)
        self.assertEqual(stats["alerts_by_severity"]["medium"]["unread"], 0)
        self.assertEqual(stats["alerts_by_severity"]["critical"]["total"], 1)
        self.assertEqual(stats["alerts_by_severity"]["critical"]["unread"], 1)

    @patch("notifications.tasks.logger")
    def test_task_error_handling(self, mock_logger):
        """Test that tasks handle errors gracefully."""
        # Create a part that will cause an error during processing
        part = self.create_part_with_stock("Error Part", 100, 50)

        # Mock an error in the alert creation
        with patch.object(
            NotificationAlert,
            "create_low_stock_alert",
            side_effect=Exception("Test error"),
        ):
            result = check_low_stock_alerts()

        # Task should complete but log the error
        self.assertEqual(result["alerts_created"], 0)
        self.assertEqual(result["parts_checked"], 1)
        mock_logger.error.assert_called()

    def test_task_configuration_structure(self):
        """Test that task configuration is properly structured."""
        from notifications.tasks import NOTIFICATION_TASK_CONFIG

        # Verify all expected tasks are configured
        expected_tasks = [
            "low_stock_check",
            "old_stock_check",
            "notification_cleanup",
            "comprehensive_check",
        ]

        for task_name in expected_tasks:
            self.assertIn(task_name, NOTIFICATION_TASK_CONFIG)

            config = NOTIFICATION_TASK_CONFIG[task_name]
            self.assertIn("function", config)
            self.assertIn("schedule_type", config)
            self.assertIn("cron", config)
            self.assertIn("description", config)

            # Verify function is callable
            self.assertTrue(callable(config["function"]))

    def test_edge_case_empty_database(self):
        """Test tasks work correctly with empty database."""
        # Ensure no parts exist
        Part.objects.all().delete()
        NotificationAlert.objects.all().delete()

        # Run tasks
        low_stock_result = check_low_stock_alerts()
        old_stock_result = check_old_stock_alerts()
        cleanup_result = cleanup_old_notifications()

        # All should complete successfully with zero results
        self.assertEqual(low_stock_result["alerts_created"], 0)
        self.assertEqual(low_stock_result["parts_checked"], 0)

        self.assertEqual(old_stock_result["alerts_created"], 0)
        self.assertEqual(old_stock_result["parts_checked"], 0)

        self.assertEqual(cleanup_result["deleted_count"], 0)

    def test_performance_with_many_parts(self):
        """Test task performance with many parts."""
        # Create many parts (simulate larger database)
        parts = []
        for i in range(50):
            part = self.create_part_with_stock(
                f"Part {i}", 100, 150
            )  # All above threshold
            parts.append(part)

        # Add one low stock part
        low_stock_part = self.create_part_with_stock("Low Stock Part", 100, 50)

        # Run low stock check
        result = check_low_stock_alerts()

        # Should find the one low stock part
        self.assertEqual(result["alerts_created"], 1)
        self.assertEqual(
            result["parts_checked"], 1
        )  # Only parts below threshold are checked
