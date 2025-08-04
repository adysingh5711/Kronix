"""End-to-end workflow tests for Kronix LIMS customization."""

from django.test import TestCase
from django.contrib.auth.models import User, Group
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from rest_framework import status

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction
from notifications.models import NotificationAlert
from notifications.tasks import check_low_stock_alerts, check_old_stock_alerts


class AdminUserWorkflowTest(TestCase):
    """Test complete Admin user workflows."""

    def setUp(self):
        """Set up test data for Admin workflows."""
        self.client = APIClient()

        # Create Admin user with full permissions
        self.admin_user = User.objects.create_user(
            username="admin_user",
            email="admin@test.com",
            password="admin123",
            is_staff=True,
            is_superuser=True,
        )

        # Create regular User
        self.regular_user = User.objects.create_user(
            username="regular_user",
            email="user@test.com",
            password="user123",
        )

        # Create test data
        self.category = PartCategory.objects.create(
            name="Test Components", description="Components for testing"
        )

        self.location = StockLocation.objects.create(
            name="Main Warehouse", description="Primary storage location"
        )

    def test_admin_complete_user_management_workflow(self):
        """Test Admin user can manage users and configure thresholds."""
        self.client.force_authenticate(user=self.admin_user)

        # 1. Admin creates a new user
        user_data = {
            "username": "new_lab_user",
            "email": "newuser@lab.com",
            "password": "newpass123",
            "first_name": "Lab",
            "last_name": "User",
        }

        # Create user via admin interface (simulated)
        new_user = User.objects.create_user(**user_data)
        self.assertEqual(User.objects.count(), 3)  # admin, regular, new

        # 2. Admin creates parts with custom thresholds
        part_data = {
            "name": "Critical Component",
            "description": "High-priority component",
            "category": self.category.id,
            "datasheet_link": "https://example.com/critical.pdf",
            "critical_low_threshold": 200,  # High threshold
        }

        # Create part via API
        url = reverse("api-part-list")
        response = self.client.post(url, part_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        part = Part.objects.get(name="Critical Component")
        self.assertEqual(part.critical_low_threshold, 200)

        # 3. Admin creates stock item
        stock_data = {
            "part": part.id,
            "quantity": 150,  # Below threshold
            "location": self.location.id,
        }

        stock_url = reverse("api-stock-list")
        response = self.client.post(stock_url, stock_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # 4. Admin modifies threshold settings
        part.critical_low_threshold = 100  # Lower threshold
        part.save()

        # 5. Admin runs notification checks
        result = check_low_stock_alerts()
        self.assertEqual(result["alerts_created"], 0)  # Now above threshold

        # 6. Admin views dashboard metrics
        dashboard_url = reverse("api-dashboard-metrics")
        response = self.client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify admin can see all metrics
        self.assertIn("summary_stats", response.data)
        self.assertIn("low_stock_items", response.data)
        self.assertIn("monthly_inward", response.data)

        # 7. Admin manages notifications
        # Create a test notification
        alert = NotificationAlert.objects.create(
            part=part,
            alert_type="system",
            message="Admin test notification",
            severity="critical",
        )

        notifications_url = reverse("api-notification-list")
        response = self.client.get(notifications_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data["results"]), 0)

        # 8. Admin can delete users (cleanup)
        new_user.delete()
        self.assertEqual(User.objects.count(), 2)

    def test_admin_threshold_configuration_workflow(self):
        """Test Admin configuring and testing threshold alerts."""
        self.client.force_authenticate(user=self.admin_user)

        # 1. Create multiple parts with different thresholds
        parts_data = [
            {
                "name": "Low Priority Part",
                "threshold": 10,
                "stock": 5,
                "should_alert": True,
            },
            {
                "name": "Medium Priority Part",
                "threshold": 50,
                "stock": 75,
                "should_alert": False,
            },
            {
                "name": "High Priority Part",
                "threshold": 100,
                "stock": 80,
                "should_alert": True,
            },
        ]

        created_parts = []
        for part_info in parts_data:
            # Create part
            part = Part.objects.create(
                name=part_info["name"],
                description=f"Test part: {part_info['name']}",
                category=self.category,
                datasheet_link=f"https://example.com/{part_info['name'].lower().replace(' ', '_')}.pdf",
                critical_low_threshold=part_info["threshold"],
            )

            # Create stock
            StockItem.objects.create(
                part=part,
                quantity=part_info["stock"],
                location=self.location,
            )

            created_parts.append((part, part_info))

        # 2. Run low stock check
        result = check_low_stock_alerts()
        expected_alerts = sum(1 for _, info in created_parts if info["should_alert"])
        self.assertEqual(result["alerts_created"], expected_alerts)

        # 3. Verify correct alerts were created
        for part, part_info in created_parts:
            alert_exists = NotificationAlert.objects.filter(
                part=part, alert_type="low_stock"
            ).exists()
            self.assertEqual(alert_exists, part_info["should_alert"])

        # 4. Admin adjusts thresholds and re-tests
        # Lower all thresholds
        for part, _ in created_parts:
            part.critical_low_threshold = 5
            part.save()

        # Clear existing alerts
        NotificationAlert.objects.filter(alert_type="low_stock").delete()

        # Run check again
        result = check_low_stock_alerts()
        # Now only the part with stock=5 should trigger (threshold=5, so stock <= threshold)
        self.assertEqual(result["alerts_created"], 0)  # 5 is not less than 5

        # Set threshold to 6 for the low stock part
        low_stock_part = created_parts[0][0]
        low_stock_part.critical_low_threshold = 6
        low_stock_part.save()

        result = check_low_stock_alerts()
        self.assertEqual(result["alerts_created"], 1)

    def test_admin_notification_management_workflow(self):
        """Test Admin managing notifications across the system."""
        self.client.force_authenticate(user=self.admin_user)

        # 1. Create various types of notifications
        part = Part.objects.create(
            name="Test Part",
            description="Part for notification testing",
            category=self.category,
            datasheet_link="https://example.com/test.pdf",
            critical_low_threshold=50,
        )

        notifications = [
            NotificationAlert.objects.create(
                part=part,
                alert_type="low_stock",
                message="Low stock alert",
                severity="high",
                user=None,  # Global
            ),
            NotificationAlert.objects.create(
                part=part,
                alert_type="old_stock",
                message="Old stock alert",
                severity="medium",
                user=self.regular_user,  # User-specific
            ),
            NotificationAlert.objects.create(
                part=None,
                alert_type="system",
                message="System maintenance",
                severity="critical",
                user=None,  # System-wide
            ),
        ]

        # 2. Admin views all notifications
        url = reverse("api-notification-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 3)

        # 3. Admin gets notification statistics
        stats_url = reverse("api-notification-statistics")
        response = self.client.get(stats_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        stats = response.data
        self.assertEqual(stats["total_alerts"], 3)
        self.assertEqual(stats["unread_alerts"], 3)
        self.assertIn("alerts_by_type", stats)
        self.assertIn("alerts_by_severity", stats)

        # 4. Admin marks notifications as read
        mark_read_url = reverse("api-notification-mark-read")
        data = {"notification_ids": [n.id for n in notifications[:2]]}
        response = self.client.post(mark_read_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 2)

        # 5. Admin dismisses notifications
        dismiss_url = reverse(
            "api-notification-dismiss", kwargs={"pk": notifications[2].id}
        )
        response = self.client.post(dismiss_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify notification was deleted
        self.assertFalse(
            NotificationAlert.objects.filter(id=notifications[2].id).exists()
        )

        # 6. Admin views updated statistics
        response = self.client.get(stats_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_alerts"], 2)
        self.assertEqual(response.data["unread_alerts"], 0)


class UserRoleWorkflowTest(TestCase):
    """Test complete User role workflows."""

    def setUp(self):
        """Set up test data for User workflows."""
        self.client = APIClient()

        # Create regular User
        self.user = User.objects.create_user(
            username="lab_user",
            email="user@lab.com",
            password="user123",
        )

        # Create test data
        self.category = PartCategory.objects.create(
            name="Lab Components", description="Laboratory components"
        )

        self.location = StockLocation.objects.create(
            name="Lab Storage", description="Laboratory storage area"
        )

        # Create parts with stock
        self.parts = []
        for i in range(3):
            part = Part.objects.create(
                name=f"Component {i+1}",
                description=f"Test component {i+1}",
                category=self.category,
                datasheet_link=f"https://example.com/component{i+1}.pdf",
                critical_low_threshold=50,
            )

            StockItem.objects.create(
                part=part,
                quantity=100,
                location=self.location,
            )

            self.parts.append(part)

    def test_user_stock_movement_workflow(self):
        """Test User performing stock movements and viewing inventory."""
        self.client.force_authenticate(user=self.user)

        part = self.parts[0]
        stock_item = StockItem.objects.get(part=part)

        # 1. User views current stock levels
        stock_url = reverse("api-stock-list")
        response = self.client.get(stock_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # 2. User performs inward stock movement
        initial_quantity = stock_item.quantity
        add_stock_data = {
            "quantity": 25,
            "notes": "Received new shipment",
            "reason_project": "Project Alpha",
        }

        # Simulate stock addition via API
        stock_item.add_stock(
            quantity=add_stock_data["quantity"],
            user=self.user,
            notes=add_stock_data["notes"],
            reason_project=add_stock_data["reason_project"],
        )

        # Verify stock was added
        stock_item.refresh_from_db()
        self.assertEqual(stock_item.quantity, initial_quantity + 25)

        # Verify transaction was logged
        transaction = StockTransaction.objects.filter(
            part=part, movement_type="Inward"
        ).latest("transaction_date")
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.quantity_changed, 25)
        self.assertEqual(transaction.reason_project, "Project Alpha")

        # 3. User performs outward stock movement
        current_quantity = stock_item.quantity
        take_stock_data = {
            "quantity": 15,
            "notes": "Used in experiment",
            "reason_project": "Lab Test 001",
        }

        stock_item.take_stock(
            quantity=take_stock_data["quantity"],
            user=self.user,
            notes=take_stock_data["notes"],
            reason_project=take_stock_data["reason_project"],
        )

        # Verify stock was removed
        stock_item.refresh_from_db()
        self.assertEqual(stock_item.quantity, current_quantity - 15)

        # Verify outward transaction was logged
        transaction = StockTransaction.objects.filter(
            part=part, movement_type="Outward"
        ).latest("transaction_date")
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.quantity_changed, 15)
        self.assertEqual(transaction.reason_project, "Lab Test 001")

        # Verify part's last_outward_date was updated
        part.refresh_from_db()
        self.assertIsNotNone(part.last_outward_date)

        # 4. User views transaction history
        # This would typically be done through a custom API endpoint
        transactions = StockTransaction.objects.filter(part=part).order_by(
            "-transaction_date"
        )
        self.assertEqual(transactions.count(), 2)
        self.assertEqual(transactions[0].movement_type, "Outward")
        self.assertEqual(transactions[1].movement_type, "Inward")

    def test_user_inventory_viewing_workflow(self):
        """Test User viewing inventory and dashboard information."""
        self.client.force_authenticate(user=self.user)

        # 1. User views dashboard
        dashboard_url = reverse("api-dashboard-metrics")
        response = self.client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify user can access dashboard data
        self.assertIn("summary_stats", response.data)
        self.assertIn("monthly_inward", response.data)
        self.assertIn("monthly_outward", response.data)

        # 2. User views parts list
        parts_url = reverse("api-part-list")
        response = self.client.get(parts_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data["results"]), 3)

        # 3. User views specific part details
        part = self.parts[0]
        part_detail_url = reverse("api-part-detail", kwargs={"pk": part.id})
        response = self.client.get(part_detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify custom fields are visible
        self.assertEqual(response.data["datasheet_link"], part.datasheet_link)
        self.assertEqual(
            response.data["critical_low_threshold"], part.critical_low_threshold
        )

        # 4. User views stock locations
        locations_url = reverse("api-location-list")
        response = self.client.get(locations_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # 5. User views their notifications
        notifications_url = reverse("api-notification-list")
        response = self.client.get(notifications_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_notification_interaction_workflow(self):
        """Test User interacting with notifications."""
        self.client.force_authenticate(user=self.user)

        # 1. Create notifications for user
        part = self.parts[0]

        # Create low stock condition
        stock_item = StockItem.objects.get(part=part)
        stock_item.quantity = 25  # Below threshold of 50
        stock_item.save()

        # Generate low stock alert
        alert = NotificationAlert.create_low_stock_alert(part)

        # Create user-specific notification
        user_alert = NotificationAlert.objects.create(
            part=part,
            alert_type="old_stock",
            message="User-specific old stock alert",
            severity="medium",
            user=self.user,
        )

        # 2. User views unread notification count
        count_url = reverse("api-notification-unread-count")
        response = self.client.get(count_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 2)

        # 3. User views notification list
        notifications_url = reverse("api-notification-list")
        response = self.client.get(notifications_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

        # 4. User marks notification as read
        mark_read_url = reverse("api-notification-mark-read")
        data = {"notification_ids": [alert.id]}
        response = self.client.post(mark_read_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 1)

        # 5. User checks updated unread count
        response = self.client.get(count_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 1)

        # 6. User dismisses their specific notification
        dismiss_url = reverse("api-notification-dismiss", kwargs={"pk": user_alert.id})
        response = self.client.post(dismiss_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify notification was deleted
        self.assertFalse(NotificationAlert.objects.filter(id=user_alert.id).exists())

    def test_user_permission_restrictions(self):
        """Test that User role has appropriate permission restrictions."""
        self.client.force_authenticate(user=self.user)

        # 1. User should NOT be able to create new parts
        part_data = {
            "name": "Unauthorized Part",
            "description": "User should not create this",
            "category": self.category.id,
            "datasheet_link": "https://example.com/unauthorized.pdf",
            "critical_low_threshold": 25,
        }

        parts_url = reverse("api-part-list")
        response = self.client.post(parts_url, part_data, format="json")
        # This should fail due to permissions (exact status depends on permission setup)
        self.assertIn(
            response.status_code,
            [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED],
        )

        # 2. User should NOT be able to modify critical thresholds
        part = self.parts[0]
        part_detail_url = reverse("api-part-detail", kwargs={"pk": part.id})

        update_data = {"critical_low_threshold": 999}
        response = self.client.patch(part_detail_url, update_data, format="json")
        # Should fail due to permissions
        self.assertIn(
            response.status_code,
            [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED],
        )

        # 3. User should NOT be able to delete parts
        response = self.client.delete(part_detail_url)
        self.assertIn(
            response.status_code,
            [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED],
        )

        # 4. User should NOT be able to manage other users
        # This would typically be tested through admin interface access
        # For now, we verify they can't access user management APIs
        users_url = "/api/user/"  # Typical user management endpoint
        response = self.client.get(users_url)
        # Should fail or return limited data
        self.assertIn(
            response.status_code,
            [
                status.HTTP_403_FORBIDDEN,
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_404_NOT_FOUND,  # If endpoint doesn't exist
            ],
        )


class NotificationGenerationWorkflowTest(TestCase):
    """Test notification generation and dashboard update workflows."""

    def setUp(self):
        """Set up test data for notification workflows."""
        self.category = PartCategory.objects.create(
            name="Test Components", description="Components for testing"
        )

        self.location = StockLocation.objects.create(
            name="Test Location", description="Test storage location"
        )

        self.user = User.objects.create_user(
            username="testuser", email="test@test.com", password="test123"
        )

    def test_complete_notification_lifecycle(self):
        """Test complete notification generation and resolution lifecycle."""
        # 1. Create part with stock above threshold
        part = Part.objects.create(
            name="Lifecycle Test Part",
            description="Part for testing notification lifecycle",
            category=self.category,
            datasheet_link="https://example.com/lifecycle.pdf",
            critical_low_threshold=100,
        )

        stock_item = StockItem.objects.create(
            part=part,
            quantity=150,  # Above threshold
            location=self.location,
        )

        # 2. Verify no alerts initially
        self.assertEqual(NotificationAlert.objects.count(), 0)

        # 3. Reduce stock below threshold
        stock_item.take_stock(
            quantity=75,  # Leaves 75, still above threshold
            user=self.user,
            notes="First usage",
        )

        # Run low stock check - should not create alert
        result = check_low_stock_alerts()
        self.assertEqual(result["alerts_created"], 0)

        # 4. Reduce stock further below threshold
        stock_item.take_stock(
            quantity=50,  # Leaves 25, below threshold of 100
            user=self.user,
            notes="Heavy usage",
        )

        # Run low stock check - should create alert
        result = check_low_stock_alerts()
        self.assertEqual(result["alerts_created"], 1)

        # Verify alert was created
        alert = NotificationAlert.objects.get(part=part, alert_type="low_stock")
        self.assertFalse(alert.is_read)
        self.assertEqual(alert.severity, "high")

        # 5. Restock above threshold
        stock_item.add_stock(
            quantity=100,  # Brings to 125, above threshold
            user=self.user,
            notes="Restocked",
        )

        # 6. Mark existing alert as read (simulating user acknowledgment)
        alert.mark_as_read()

        # 7. Run low stock check again - should not create new alert
        result = check_low_stock_alerts()
        self.assertEqual(result["alerts_created"], 0)

        # 8. Reduce stock below threshold again
        stock_item.take_stock(
            quantity=50,  # Brings to 75, below threshold
            user=self.user,
            notes="Usage again",
        )

        # Run low stock check - should create new alert since previous was read
        result = check_low_stock_alerts()
        self.assertEqual(result["alerts_created"], 1)

        # Should now have 2 alerts total (1 read, 1 unread)
        self.assertEqual(NotificationAlert.objects.filter(part=part).count(), 2)
        self.assertEqual(
            NotificationAlert.objects.filter(part=part, is_read=False).count(), 1
        )

    def test_old_stock_notification_workflow(self):
        """Test old stock notification generation workflow."""
        # 1. Create part with recent activity
        part = Part.objects.create(
            name="Old Stock Test Part",
            description="Part for testing old stock notifications",
            category=self.category,
            datasheet_link="https://example.com/oldstock.pdf",
            critical_low_threshold=50,
            last_outward_date=timezone.now() - timedelta(days=30),  # Recent
        )

        StockItem.objects.create(
            part=part,
            quantity=100,
            location=self.location,
        )

        # 2. Run old stock check - should not create alert (only 30 days)
        result = check_old_stock_alerts()
        self.assertEqual(result["alerts_created"], 0)

        # 3. Simulate old stock by updating last_outward_date
        part.last_outward_date = timezone.now() - timedelta(days=120)  # Old
        part.save()

        # 4. Run old stock check - should create alert
        result = check_old_stock_alerts()
        self.assertEqual(result["alerts_created"], 1)

        # Verify alert was created
        alert = NotificationAlert.objects.get(part=part, alert_type="old_stock")
        self.assertFalse(alert.is_read)
        self.assertEqual(alert.severity, "medium")
        self.assertIn("120", alert.message)

        # 5. Simulate stock movement to update last_outward_date
        stock_item = StockItem.objects.get(part=part)
        stock_item.take_stock(
            quantity=10,
            user=self.user,
            notes="Recent usage",
        )

        # Verify last_outward_date was updated
        part.refresh_from_db()
        self.assertGreater(part.last_outward_date, timezone.now() - timedelta(days=1))

        # 6. Mark existing alert as read
        alert.mark_as_read()

        # 7. Run old stock check again - should not create new alert
        result = check_old_stock_alerts()
        self.assertEqual(result["alerts_created"], 0)

    def test_dashboard_updates_with_stock_changes(self):
        """Test that dashboard metrics update correctly with stock changes."""
        client = APIClient()
        client.force_authenticate(user=self.user)

        # 1. Create parts with different stock levels
        parts_data = [
            {"name": "High Stock Part", "threshold": 50, "stock": 200},
            {"name": "Low Stock Part", "threshold": 100, "stock": 75},
            {"name": "Critical Stock Part", "threshold": 150, "stock": 25},
        ]

        parts = []
        for part_info in parts_data:
            part = Part.objects.create(
                name=part_info["name"],
                description=f"Test part: {part_info['name']}",
                category=self.category,
                datasheet_link=f"https://example.com/{part_info['name'].lower().replace(' ', '_')}.pdf",
                critical_low_threshold=part_info["threshold"],
            )

            StockItem.objects.create(
                part=part,
                quantity=part_info["stock"],
                location=self.location,
            )

            parts.append(part)

        # 2. Get initial dashboard metrics
        dashboard_url = reverse("api-dashboard-metrics")
        response = client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        initial_metrics = response.data
        initial_low_stock_count = len(initial_metrics["low_stock_items"])
        self.assertEqual(
            initial_low_stock_count, 2
        )  # Low Stock Part and Critical Stock Part

        # 3. Perform stock movements
        high_stock_item = StockItem.objects.get(part__name="High Stock Part")
        low_stock_item = StockItem.objects.get(part__name="Low Stock Part")

        # Add stock to low stock part (should remove from low stock list)
        low_stock_item.add_stock(
            quantity=50,  # Brings to 125, above threshold of 100
            user=self.user,
            notes="Restocked",
        )

        # Remove stock from high stock part (should add to low stock list)
        high_stock_item.take_stock(
            quantity=175,  # Brings to 25, below threshold of 50
            user=self.user,
            notes="Heavy usage",
        )

        # 4. Get updated dashboard metrics
        response = client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated_metrics = response.data
        updated_low_stock_count = len(updated_metrics["low_stock_items"])

        # Should still have 2 low stock items (Critical Stock Part and now High Stock Part)
        self.assertEqual(updated_low_stock_count, 2)

        # Verify the correct parts are in low stock list
        low_stock_names = [
            item["part_name"] for item in updated_metrics["low_stock_items"]
        ]
        self.assertIn("Critical Stock Part", low_stock_names)
        self.assertIn("High Stock Part", low_stock_names)
        self.assertNotIn("Low Stock Part", low_stock_names)

        # 5. Verify transaction data is reflected
        self.assertGreater(len(updated_metrics["monthly_inward"]), 0)
        self.assertGreater(len(updated_metrics["monthly_outward"]), 0)

        # 6. Verify summary statistics
        summary = updated_metrics["summary_stats"]
        self.assertEqual(summary["total_active_parts"], 3)
        self.assertEqual(summary["low_stock_count"], 2)
        self.assertGreater(summary["total_transactions"], 0)
