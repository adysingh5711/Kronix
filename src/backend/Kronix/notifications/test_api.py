"""API tests for Kronix LIMS notification system and dashboard metrics."""

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from rest_framework import status

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction
from notifications.models import NotificationAlert


class NotificationAPITest(TestCase):
    """Test cases for notification API endpoints."""

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()

        # Create users
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="testpass123",
            is_superuser=True,
        )

        self.regular_user = User.objects.create_user(
            username="user", email="user@test.com", password="testpass123"
        )

        # Create test data
        self.category = PartCategory.objects.create(
            name="Electronics", description="Electronic components"
        )

        self.part = Part.objects.create(
            name="Test Resistor",
            description="10K Ohm resistor",
            category=self.category,
            datasheet_link="https://example.com/resistor.pdf",
            critical_low_threshold=50,
        )

        # Create notifications
        self.global_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Global low stock alert",
            severity="high",
            user=None,  # Global alert
        )

        self.user_alert = NotificationAlert.objects.create(
            part=self.part,
            alert_type="old_stock",
            message="User-specific alert",
            severity="medium",
            user=self.regular_user,
        )

        self.admin_alert = NotificationAlert.objects.create(
            part=None,
            alert_type="system",
            message="Admin system alert",
            severity="critical",
            user=self.admin_user,
        )

    def test_notification_list_authenticated(self):
        """Test notification list endpoint with authentication."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Regular user should see global alert and their own alert
        self.assertEqual(len(response.data["results"]), 2)

        alert_ids = [alert["id"] for alert in response.data["results"]]
        self.assertIn(self.global_alert.id, alert_ids)
        self.assertIn(self.user_alert.id, alert_ids)
        self.assertNotIn(self.admin_alert.id, alert_ids)

    def test_notification_list_admin(self):
        """Test notification list endpoint as admin."""
        self.client.force_authenticate(user=self.admin_user)

        url = reverse("api-notification-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Admin should see all alerts
        self.assertEqual(len(response.data["results"]), 3)

    def test_notification_list_unauthenticated(self):
        """Test notification list endpoint without authentication."""
        url = reverse("api-notification-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_notification_detail(self):
        """Test notification detail endpoint."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-detail", kwargs={"pk": self.global_alert.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.global_alert.id)
        self.assertEqual(response.data["message"], "Global low stock alert")

    def test_notification_detail_access_denied(self):
        """Test notification detail access denied for other user's alerts."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-detail", kwargs={"pk": self.admin_alert.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_mark_notifications_read(self):
        """Test marking notifications as read."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-mark-read")
        data = {"notification_ids": [self.global_alert.id, self.user_alert.id]}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 2)

        # Verify notifications were marked as read
        self.global_alert.refresh_from_db()
        self.user_alert.refresh_from_db()
        self.assertTrue(self.global_alert.is_read)
        self.assertTrue(self.user_alert.is_read)

    def test_mark_notifications_read_invalid_ids(self):
        """Test marking notifications as read with invalid IDs."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-mark-read")
        data = {"notification_ids": [99999]}  # Non-existent ID
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_mark_all_notifications_read(self):
        """Test marking all notifications as read."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-mark-all-read")
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 2)  # Global + user alert

    def test_notification_statistics(self):
        """Test notification statistics endpoint."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-statistics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify statistics structure
        self.assertIn("total_alerts", response.data)
        self.assertIn("unread_alerts", response.data)
        self.assertIn("alerts_by_type", response.data)
        self.assertIn("alerts_by_severity", response.data)

        # Regular user should see 2 alerts (global + their own)
        self.assertEqual(response.data["total_alerts"], 2)

    def test_unread_notification_count(self):
        """Test unread notification count endpoint."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-unread-count")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 2)

    def test_recent_notifications(self):
        """Test recent notifications endpoint."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-recent")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("notifications", response.data)
        self.assertIn("count", response.data)
        self.assertEqual(response.data["count"], 2)

    def test_dismiss_notification(self):
        """Test dismissing a notification."""
        self.client.force_authenticate(user=self.regular_user)

        url = reverse("api-notification-dismiss", kwargs={"pk": self.user_alert.id})
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify notification was deleted
        self.assertFalse(
            NotificationAlert.objects.filter(id=self.user_alert.id).exists()
        )

    def test_notification_filtering(self):
        """Test notification filtering by type and severity."""
        self.client.force_authenticate(user=self.regular_user)

        # Filter by alert type
        url = reverse("api-notification-list")
        response = self.client.get(url, {"alert_type": "low_stock"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["alert_type"], "low_stock")

        # Filter by severity
        response = self.client.get(url, {"severity": "high"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["severity"], "high")


class DashboardMetricsAPITest(TestCase):
    """Test cases for dashboard metrics API endpoints."""

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="testuser", email="test@test.com", password="testpass123"
        )

        # Create test data
        self.category = PartCategory.objects.create(
            name="Electronics", description="Electronic components"
        )

        self.location = StockLocation.objects.create(
            name="Test Location", description="Test location"
        )

        # Create parts with different stock levels
        self.low_stock_part = Part.objects.create(
            name="Low Stock Part",
            description="Part with low stock",
            category=self.category,
            datasheet_link="https://example.com/low.pdf",
            critical_low_threshold=100,
        )

        self.normal_stock_part = Part.objects.create(
            name="Normal Stock Part",
            description="Part with normal stock",
            category=self.category,
            datasheet_link="https://example.com/normal.pdf",
            critical_low_threshold=50,
        )

        self.old_stock_part = Part.objects.create(
            name="Old Stock Part",
            description="Part with old stock",
            category=self.category,
            datasheet_link="https://example.com/old.pdf",
            critical_low_threshold=25,
            last_outward_date=timezone.now() - timedelta(days=120),
        )

        # Create stock items
        StockItem.objects.create(
            part=self.low_stock_part,
            quantity=50,  # Below threshold of 100
            location=self.location,
        )

        StockItem.objects.create(
            part=self.normal_stock_part,
            quantity=100,  # Above threshold of 50
            location=self.location,
        )

        StockItem.objects.create(
            part=self.old_stock_part,
            quantity=75,  # Above threshold but old
            location=self.location,
        )

        # Create stock transactions
        StockTransaction.objects.create(
            part=self.normal_stock_part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=50,
            reason_project="Test inward",
        )

        StockTransaction.objects.create(
            part=self.normal_stock_part,
            user=self.user,
            movement_type="Outward",
            quantity_changed=25,
            reason_project="Test outward",
        )

    def test_dashboard_metrics_authenticated(self):
        """Test dashboard metrics endpoint with authentication."""
        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify response structure
        self.assertIn("timestamp", response.data)
        self.assertIn("monthly_inward", response.data)
        self.assertIn("monthly_outward", response.data)
        self.assertIn("low_stock_items", response.data)
        self.assertIn("old_stock_items", response.data)
        self.assertIn("summary_stats", response.data)

    def test_dashboard_metrics_unauthenticated(self):
        """Test dashboard metrics endpoint without authentication."""
        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_dashboard_metrics_low_stock_detection(self):
        """Test that dashboard correctly identifies low stock items."""
        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        low_stock_items = response.data["low_stock_items"]
        self.assertEqual(len(low_stock_items), 1)

        low_stock_item = low_stock_items[0]
        self.assertEqual(low_stock_item["part_name"], "Low Stock Part")
        self.assertEqual(low_stock_item["current_stock"], 50)
        self.assertEqual(low_stock_item["critical_threshold"], 100)
        self.assertEqual(low_stock_item["stock_deficit"], 50)

    def test_dashboard_metrics_old_stock_detection(self):
        """Test that dashboard correctly identifies old stock items."""
        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        old_stock_items = response.data["old_stock_items"]
        self.assertEqual(len(old_stock_items), 1)

        old_stock_item = old_stock_items[0]
        self.assertEqual(old_stock_item["part_name"], "Old Stock Part")
        self.assertGreaterEqual(old_stock_item["days_since_movement"], 120)

    def test_dashboard_metrics_monthly_data(self):
        """Test that dashboard returns monthly transaction data."""
        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        monthly_inward = response.data["monthly_inward"]
        monthly_outward = response.data["monthly_outward"]

        # Should have data for current month
        self.assertGreater(len(monthly_inward), 0)
        self.assertGreater(len(monthly_outward), 0)

        # Verify data structure
        if monthly_inward:
            inward_data = monthly_inward[0]
            self.assertIn("month", inward_data)
            self.assertIn("month_name", inward_data)
            self.assertIn("count", inward_data)
            self.assertIn("quantity", inward_data)

    def test_dashboard_metrics_summary_stats(self):
        """Test dashboard summary statistics."""
        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        summary_stats = response.data["summary_stats"]

        # Verify summary statistics structure
        self.assertIn("total_active_parts", summary_stats)
        self.assertIn("low_stock_count", summary_stats)
        self.assertIn("old_stock_count", summary_stats)
        self.assertIn("total_transactions", summary_stats)
        self.assertIn("recent_transactions_30d", summary_stats)
        self.assertIn("low_stock_percentage", summary_stats)
        self.assertIn("old_stock_percentage", summary_stats)

        # Verify counts match our test data
        self.assertEqual(summary_stats["total_active_parts"], 3)
        self.assertEqual(summary_stats["low_stock_count"], 1)
        self.assertEqual(summary_stats["old_stock_count"], 1)
        self.assertEqual(summary_stats["total_transactions"], 2)

    def test_dashboard_metrics_custom_date_range(self):
        """Test dashboard metrics with custom date range."""
        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url, {"months": 6})

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Should still return valid data structure
        self.assertIn("monthly_inward", response.data)
        self.assertIn("monthly_outward", response.data)

    def test_dashboard_metrics_error_handling(self):
        """Test dashboard metrics error handling."""
        self.client.force_authenticate(user=self.user)

        # Test with invalid months parameter
        url = reverse("api-dashboard-metrics")
        response = self.client.get(url, {"months": "invalid"})

        # Should handle gracefully and use default
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_dashboard_metrics_empty_data(self):
        """Test dashboard metrics with no data."""
        # Clear all data
        StockTransaction.objects.all().delete()
        StockItem.objects.all().delete()
        Part.objects.all().delete()

        self.client.force_authenticate(user=self.user)

        url = reverse("api-dashboard-metrics")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Should return empty lists but valid structure
        self.assertEqual(len(response.data["low_stock_items"]), 0)
        self.assertEqual(len(response.data["old_stock_items"]), 0)
        self.assertEqual(response.data["summary_stats"]["total_active_parts"], 0)

    def test_api_permissions(self):
        """Test that API endpoints require proper permissions."""
        # Test without authentication
        endpoints = [
            reverse("api-notification-list"),
            reverse("api-notification-statistics"),
            reverse("api-dashboard-metrics"),
            reverse("api-notification-unread-count"),
        ]

        for endpoint in endpoints:
            response = self.client.get(endpoint)
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
