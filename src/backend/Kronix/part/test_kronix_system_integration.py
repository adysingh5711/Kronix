"""System integration tests for complete Kronix LIMS workflows."""

from django.test import TestCase, TransactionTestCase
from django.contrib.auth.models import User, Group, Permission
from django.urls import reverse
from django.utils import timezone
from django.core.management import call_command
from django.test.utils import override_settings
from datetime import timedelta
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction
from notifications.models import NotificationAlert
from notifications.tasks import (
    check_low_stock_alerts,
    check_old_stock_alerts,
    run_all_notification_checks,
)


class SystemIntegrationTest(TransactionTestCase):
    """Test complete system integration across all components."""

    def setUp(self):
        """Set up comprehensive test environment."""
        # Create user groups and permissions
        self.admin_group = Group.objects.create(name="Administrators")
        self.user_group = Group.objects.create(name="Users")

        # Create users with different roles
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@lab.com",
            password="admin123",
            is_staff=True,
            is_superuser=True,
        )
        self.admin_user.groups.add(self.admin_group)

        self.lab_user = User.objects.create_user(
            username="labuser", email="labuser@lab.com", password="user123"
        )
        self.lab_user.groups.add(self.user_group)

        # Create test data structure
        self.categories = []
        for i in range(3):
            category = PartCategory.objects.create(
                name=f"Category {i+1}", description=f"Test category {i+1}"
            )
            self.categories.append(category)

        self.locations = []
        for i in range(2):
            location = StockLocation.objects.create(
                name=f"Location {i+1}", description=f"Test location {i+1}"
            )
            self.locations.append(location)

    def test_complete_lab_workflow_scenario(self):
        """Test a complete laboratory workflow from setup to operations."""
        admin_client = APIClient()
        user_client = APIClient()

        admin_client.force_authenticate(user=self.admin_user)
        user_client.force_authenticate(user=self.lab_user)

        # Phase 1: Admin sets up the system
        print("Phase 1: System Setup by Admin")

        # Admin creates parts with custom fields
        parts_data = [
            {
                "name": "Resistor 10K",
                "description": "10K Ohm precision resistor",
                "category": self.categories[0].id,
                "datasheet_link": "https://example.com/resistor_10k.pdf",
                "critical_low_threshold": 100,
            },
            {
                "name": "Capacitor 100uF",
                "description": "100uF electrolytic capacitor",
                "category": self.categories[0].id,
                "datasheet_link": "https://example.com/capacitor_100uf.pdf",
                "critical_low_threshold": 50,
            },
            {
                "name": "IC ATmega328P",
                "description": "ATmega328P microcontroller",
                "category": self.categories[1].id,
                "datasheet_link": "https://example.com/atmega328p.pdf",
                "critical_low_threshold": 25,
            },
        ]

        created_parts = []
        parts_url = reverse("api-part-list")

        for part_data in parts_data:
            response = admin_client.post(parts_url, part_data, format="json")
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            created_parts.append(Part.objects.get(id=response.data["id"]))

        # Admin creates initial stock
        stock_url = reverse("api-stock-list")
        initial_stock_data = [
            {
                "part": created_parts[0].id,
                "quantity": 200,
                "location": self.locations[0].id,
            },
            {
                "part": created_parts[1].id,
                "quantity": 75,
                "location": self.locations[0].id,
            },
            {
                "part": created_parts[2].id,
                "quantity": 30,
                "location": self.locations[1].id,
            },
        ]

        stock_items = []
        for stock_data in initial_stock_data:
            response = admin_client.post(stock_url, stock_data, format="json")
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            stock_items.append(StockItem.objects.get(id=response.data["id"]))

        # Phase 2: Lab user performs daily operations
        print("Phase 2: Daily Lab Operations")

        # User views dashboard
        dashboard_url = reverse("api-dashboard-metrics")
        response = user_client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        initial_dashboard = response.data
        self.assertEqual(initial_dashboard["summary_stats"]["total_active_parts"], 3)
        self.assertEqual(
            len(initial_dashboard["low_stock_items"]), 0
        )  # All above threshold

        # User performs stock movements for a project
        project_name = "Project Alpha - Prototype Build"

        # Take resistors for project
        resistor_stock = stock_items[0]
        resistor_stock.take_stock(
            quantity=50,
            user=self.lab_user,
            notes="Used in prototype circuit",
            reason_project=project_name,
        )

        # Take capacitors for project
        capacitor_stock = stock_items[1]
        capacitor_stock.take_stock(
            quantity=30,
            user=self.lab_user,
            notes="Power supply filtering",
            reason_project=project_name,
        )

        # Take microcontrollers for project
        ic_stock = stock_items[2]
        ic_stock.take_stock(
            quantity=10,
            user=self.lab_user,
            notes="Main controller",
            reason_project=project_name,
        )

        # Verify transactions were logged
        project_transactions = StockTransaction.objects.filter(
            reason_project=project_name
        )
        self.assertEqual(project_transactions.count(), 3)

        # Verify all transactions are outward and have correct user
        for transaction in project_transactions:
            self.assertEqual(transaction.movement_type, "Outward")
            self.assertEqual(transaction.user, self.lab_user)
            self.assertEqual(transaction.reason_project, project_name)

        # Phase 3: System generates notifications
        print("Phase 3: Automated Notification Generation")

        # Reduce stock further to trigger low stock alerts
        capacitor_stock.take_stock(
            quantity=20,  # Brings to 25, below threshold of 50
            user=self.lab_user,
            notes="Additional usage",
            reason_project="Project Beta",
        )

        ic_stock.take_stock(
            quantity=10,  # Brings to 10, below threshold of 25
            user=self.lab_user,
            notes="Second prototype",
            reason_project="Project Beta",
        )

        # Run notification checks
        low_stock_result = check_low_stock_alerts()
        self.assertEqual(low_stock_result["alerts_created"], 2)  # Capacitor and IC

        # Verify alerts were created
        capacitor_alert = NotificationAlert.objects.get(
            part=created_parts[1], alert_type="low_stock"
        )
        ic_alert = NotificationAlert.objects.get(
            part=created_parts[2], alert_type="low_stock"
        )

        self.assertFalse(capacitor_alert.is_read)
        self.assertFalse(ic_alert.is_read)

        # Phase 4: User responds to notifications
        print("Phase 4: Notification Response")

        # User checks notifications
        notifications_url = reverse("api-notification-list")
        response = user_client.get(notifications_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

        # User views updated dashboard
        response = user_client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated_dashboard = response.data
        self.assertEqual(len(updated_dashboard["low_stock_items"]), 2)

        # Verify low stock items are correctly identified
        low_stock_names = [
            item["part_name"] for item in updated_dashboard["low_stock_items"]
        ]
        self.assertIn("Capacitor 100uF", low_stock_names)
        self.assertIn("IC ATmega328P", low_stock_names)

        # Phase 5: Admin restocks and manages system
        print("Phase 5: Admin Restocking and Management")

        # Admin adds stock to address low stock alerts
        capacitor_stock.add_stock(
            quantity=100,  # Brings to 125, above threshold
            user=self.admin_user,
            notes="Restocked from supplier",
            reason_project="Inventory Management",
        )

        ic_stock.add_stock(
            quantity=50,  # Brings to 60, above threshold
            user=self.admin_user,
            notes="Emergency restock",
            reason_project="Inventory Management",
        )

        # Admin marks notifications as read
        mark_read_url = reverse("api-notification-mark-read")
        notification_ids = [capacitor_alert.id, ic_alert.id]
        response = admin_client.post(
            mark_read_url, {"notification_ids": notification_ids}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 2)

        # Phase 6: Verify system state
        print("Phase 6: System State Verification")

        # Check final dashboard state
        response = admin_client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        final_dashboard = response.data
        self.assertEqual(len(final_dashboard["low_stock_items"]), 0)  # All restocked

        # Verify transaction history
        all_transactions = StockTransaction.objects.all().order_by("transaction_date")
        self.assertEqual(
            all_transactions.count(), 8
        )  # 3 initial + 3 project + 2 restock

        # Verify monthly data includes all transactions
        self.assertGreater(len(final_dashboard["monthly_inward"]), 0)
        self.assertGreater(len(final_dashboard["monthly_outward"]), 0)

        # Verify part last_outward_date was updated
        for part in created_parts:
            part.refresh_from_db()
            self.assertIsNotNone(part.last_outward_date)

    def test_old_stock_detection_workflow(self):
        """Test complete old stock detection and management workflow."""
        admin_client = APIClient()
        admin_client.force_authenticate(user=self.admin_user)

        # Create parts with different ages
        old_part = Part.objects.create(
            name="Old Component",
            description="Component that hasn't moved in months",
            category=self.categories[0],
            datasheet_link="https://example.com/old.pdf",
            critical_low_threshold=50,
            last_outward_date=timezone.now() - timedelta(days=150),  # Very old
        )

        recent_part = Part.objects.create(
            name="Recent Component",
            description="Recently used component",
            category=self.categories[0],
            datasheet_link="https://example.com/recent.pdf",
            critical_low_threshold=50,
            last_outward_date=timezone.now() - timedelta(days=30),  # Recent
        )

        # Create stock for both parts
        StockItem.objects.create(
            part=old_part, quantity=100, location=self.locations[0]
        )

        StockItem.objects.create(
            part=recent_part, quantity=100, location=self.locations[0]
        )

        # Run old stock check
        old_stock_result = check_old_stock_alerts()
        self.assertEqual(old_stock_result["alerts_created"], 1)  # Only old part

        # Verify alert was created for old part only
        old_alert = NotificationAlert.objects.get(part=old_part, alert_type="old_stock")
        self.assertIn("150", old_alert.message)

        # Verify no alert for recent part
        self.assertFalse(
            NotificationAlert.objects.filter(
                part=recent_part, alert_type="old_stock"
            ).exists()
        )

        # Admin views dashboard and sees old stock
        dashboard_url = reverse("api-dashboard-metrics")
        response = admin_client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        old_stock_items = response.data["old_stock_items"]
        self.assertEqual(len(old_stock_items), 1)
        self.assertEqual(old_stock_items[0]["part_name"], "Old Component")

        # Simulate using the old stock to update its status
        old_stock_item = StockItem.objects.get(part=old_part)
        old_stock_item.take_stock(
            quantity=10,
            user=self.admin_user,
            notes="Finally used old stock",
            reason_project="Cleanup Project",
        )

        # Verify last_outward_date was updated
        old_part.refresh_from_db()
        self.assertGreater(
            old_part.last_outward_date, timezone.now() - timedelta(minutes=5)
        )

        # Run old stock check again - should not create new alert
        old_stock_result = check_old_stock_alerts()
        self.assertEqual(old_stock_result["alerts_created"], 0)

    def test_role_based_access_integration(self):
        """Test role-based access control across the entire system."""
        admin_client = APIClient()
        user_client = APIClient()

        admin_client.force_authenticate(user=self.admin_user)
        user_client.force_authenticate(user=self.lab_user)

        # Create test part
        part = Part.objects.create(
            name="Access Test Part",
            description="Part for testing access control",
            category=self.categories[0],
            datasheet_link="https://example.com/access_test.pdf",
            critical_low_threshold=50,
        )

        stock_item = StockItem.objects.create(
            part=part, quantity=100, location=self.locations[0]
        )

        # Test Admin capabilities
        print("Testing Admin Access Rights")

        # Admin can create parts
        part_data = {
            "name": "Admin Created Part",
            "description": "Part created by admin",
            "category": self.categories[0].id,
            "datasheet_link": "https://example.com/admin_part.pdf",
            "critical_low_threshold": 75,
        }

        parts_url = reverse("api-part-list")
        response = admin_client.post(parts_url, part_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Admin can modify thresholds
        part_detail_url = reverse("api-part-detail", kwargs={"pk": part.id})
        response = admin_client.patch(
            part_detail_url, {"critical_low_threshold": 25}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Admin can view all notifications
        notifications_url = reverse("api-notification-list")
        response = admin_client.get(notifications_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Test User restrictions
        print("Testing User Access Restrictions")

        # User should NOT be able to create parts
        response = user_client.post(parts_url, part_data, format="json")
        self.assertIn(
            response.status_code,
            [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED],
        )

        # User should NOT be able to modify thresholds
        response = user_client.patch(
            part_detail_url, {"critical_low_threshold": 999}, format="json"
        )
        self.assertIn(
            response.status_code,
            [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED],
        )

        # User CAN view parts (read-only)
        response = user_client.get(part_detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # User CAN perform stock movements
        # This would be tested through the stock movement interface
        # For now, we test the underlying functionality
        initial_quantity = stock_item.quantity

        stock_item.take_stock(
            quantity=15,
            user=self.lab_user,
            notes="User stock movement",
            reason_project="User Project",
        )

        stock_item.refresh_from_db()
        self.assertEqual(stock_item.quantity, initial_quantity - 15)

        # Verify transaction was logged with user
        transaction = StockTransaction.objects.filter(
            part=part, user=self.lab_user, movement_type="Outward"
        ).latest("transaction_date")

        self.assertEqual(transaction.quantity_changed, 15)
        self.assertEqual(transaction.reason_project, "User Project")

    def test_system_resilience_and_error_handling(self):
        """Test system resilience under various error conditions."""
        client = APIClient()
        client.force_authenticate(user=self.admin_user)

        # Test with invalid data
        print("Testing Error Handling")

        # Test part creation with invalid datasheet URL
        invalid_part_data = {
            "name": "Invalid Part",
            "description": "Part with invalid datasheet",
            "category": self.categories[0].id,
            "datasheet_link": "not-a-valid-url",
            "critical_low_threshold": 50,
        }

        parts_url = reverse("api-part-list")
        response = client.post(parts_url, invalid_part_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Test part creation with negative threshold
        negative_threshold_data = {
            "name": "Negative Threshold Part",
            "description": "Part with negative threshold",
            "category": self.categories[0].id,
            "datasheet_link": "https://example.com/valid.pdf",
            "critical_low_threshold": -10,
        }

        response = client.post(parts_url, negative_threshold_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Test dashboard with no data
        dashboard_url = reverse("api-dashboard-metrics")
        response = client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Should handle empty data gracefully
        self.assertIn("summary_stats", response.data)
        self.assertEqual(response.data["summary_stats"]["total_active_parts"], 0)

        # Test notification system with database errors
        with patch(
            "notifications.models.NotificationAlert.objects.create"
        ) as mock_create:
            mock_create.side_effect = Exception("Database error")

            # Should handle notification creation errors gracefully
            result = check_low_stock_alerts()
            self.assertIn("alerts_created", result)
            # Should not crash, even if individual alerts fail

    def test_data_consistency_across_operations(self):
        """Test data consistency across all system operations."""
        client = APIClient()
        client.force_authenticate(user=self.admin_user)

        # Create comprehensive test scenario
        part = Part.objects.create(
            name="Consistency Test Part",
            description="Part for testing data consistency",
            category=self.categories[0],
            datasheet_link="https://example.com/consistency.pdf",
            critical_low_threshold=100,
        )

        stock_item = StockItem.objects.create(
            part=part, quantity=200, location=self.locations[0]
        )

        # Perform series of operations
        operations = [
            {"type": "take", "quantity": 50, "project": "Project 1"},
            {"type": "add", "quantity": 25, "project": "Restock 1"},
            {"type": "take", "quantity": 75, "project": "Project 2"},
            {"type": "take", "quantity": 30, "project": "Project 3"},
            {"type": "add", "quantity": 40, "project": "Restock 2"},
        ]

        expected_quantity = 200
        for operation in operations:
            if operation["type"] == "take":
                stock_item.take_stock(
                    quantity=operation["quantity"],
                    user=self.admin_user,
                    reason_project=operation["project"],
                )
                expected_quantity -= operation["quantity"]
            else:  # add
                stock_item.add_stock(
                    quantity=operation["quantity"],
                    user=self.admin_user,
                    reason_project=operation["project"],
                )
                expected_quantity += operation["quantity"]

        # Verify final stock quantity is consistent
        stock_item.refresh_from_db()
        self.assertEqual(stock_item.quantity, expected_quantity)

        # Verify all transactions were logged
        transactions = StockTransaction.objects.filter(part=part).order_by(
            "transaction_date"
        )
        self.assertEqual(transactions.count(), len(operations))

        # Verify transaction quantities sum correctly
        inward_total = sum(
            t.quantity_changed for t in transactions if t.movement_type == "Inward"
        )
        outward_total = sum(
            t.quantity_changed for t in transactions if t.movement_type == "Outward"
        )

        expected_inward = sum(
            op["quantity"] for op in operations if op["type"] == "add"
        )
        expected_outward = sum(
            op["quantity"] for op in operations if op["type"] == "take"
        )

        self.assertEqual(inward_total, expected_inward)
        self.assertEqual(outward_total, expected_outward)

        # Verify part's last_outward_date was updated
        part.refresh_from_db()
        self.assertIsNotNone(part.last_outward_date)

        # Verify dashboard reflects accurate data
        dashboard_url = reverse("api-dashboard-metrics")
        response = client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        dashboard_data = response.data
        self.assertEqual(
            dashboard_data["summary_stats"]["total_transactions"], len(operations)
        )

    def test_comprehensive_notification_workflow(self):
        """Test complete notification workflow from generation to resolution."""
        admin_client = APIClient()
        user_client = APIClient()

        admin_client.force_authenticate(user=self.admin_user)
        user_client.force_authenticate(user=self.lab_user)

        # Create parts that will trigger different types of notifications
        low_stock_part = Part.objects.create(
            name="Low Stock Component",
            description="Component that will trigger low stock alert",
            category=self.categories[0],
            datasheet_link="https://example.com/lowstock.pdf",
            critical_low_threshold=100,
        )

        old_stock_part = Part.objects.create(
            name="Old Stock Component",
            description="Component that will trigger old stock alert",
            category=self.categories[1],
            datasheet_link="https://example.com/oldstock.pdf",
            critical_low_threshold=50,
            last_outward_date=timezone.now() - timedelta(days=120),
        )

        # Create stock items
        low_stock_item = StockItem.objects.create(
            part=low_stock_part,
            quantity=75,  # Below threshold of 100
            location=self.locations[0],
        )

        old_stock_item = StockItem.objects.create(
            part=old_stock_part,
            quantity=100,  # Above threshold but old
            location=self.locations[1],
        )

        # Run comprehensive notification check
        result = run_all_notification_checks()

        # Verify both types of alerts were created
        self.assertEqual(result["summary"]["total_alerts_created"], 2)

        # Verify specific alerts exist
        low_stock_alert = NotificationAlert.objects.get(
            part=low_stock_part, alert_type="low_stock"
        )
        old_stock_alert = NotificationAlert.objects.get(
            part=old_stock_part, alert_type="old_stock"
        )

        # User views notifications
        notifications_url = reverse("api-notification-list")
        response = user_client.get(notifications_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

        # User gets notification statistics
        stats_url = reverse("api-notification-statistics")
        response = user_client.get(stats_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        stats = response.data
        self.assertEqual(stats["total_alerts"], 2)
        self.assertEqual(stats["unread_alerts"], 2)
        self.assertEqual(stats["alerts_by_type"]["low_stock"]["total"], 1)
        self.assertEqual(stats["alerts_by_type"]["old_stock"]["total"], 1)

        # User addresses the issues
        # 1. Restock the low stock item
        low_stock_item.add_stock(
            quantity=50,  # Brings to 125, above threshold
            user=self.lab_user,
            notes="Restocked after alert",
            reason_project="Alert Response",
        )

        # 2. Use the old stock item
        old_stock_item.take_stock(
            quantity=10,
            user=self.lab_user,
            notes="Used old stock",
            reason_project="Cleanup",
        )

        # Mark notifications as read
        mark_read_url = reverse("api-notification-mark-read")
        response = user_client.post(
            mark_read_url,
            {"notification_ids": [low_stock_alert.id, old_stock_alert.id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 2)

        # Verify dashboard reflects resolved issues
        dashboard_url = reverse("api-dashboard-metrics")
        response = user_client.get(dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        dashboard_data = response.data
        self.assertEqual(len(dashboard_data["low_stock_items"]), 0)  # Resolved
        self.assertEqual(len(dashboard_data["old_stock_items"]), 0)  # Resolved

        # Run notification checks again - should not create duplicates
        result = run_all_notification_checks()
        self.assertEqual(result["summary"]["total_alerts_created"], 0)

    def test_system_scalability_simulation(self):
        """Test system behavior under scaled conditions."""
        # Create a moderate-scale dataset
        print("Creating scaled test dataset...")

        # Create multiple categories and locations
        categories = []
        for i in range(5):
            category = PartCategory.objects.create(
                name=f"Scale Category {i+1}",
                description=f"Category {i+1} for scale testing",
            )
            categories.append(category)

        locations = []
        for i in range(3):
            location = StockLocation.objects.create(
                name=f"Scale Location {i+1}",
                description=f"Location {i+1} for scale testing",
            )
            locations.append(location)

        # Create parts and stock items
        parts = []
        for i in range(100):
            part = Part.objects.create(
                name=f"Scale Part {i+1}",
                description=f"Part {i+1} for scale testing",
                category=categories[i % len(categories)],
                datasheet_link=f"https://example.com/scale_part_{i+1}.pdf",
                critical_low_threshold=50 + (i % 50),
            )

            StockItem.objects.create(
                part=part,
                quantity=100 + (i % 100),
                location=locations[i % len(locations)],
            )

            parts.append(part)

        # Create transactions for realistic data
        for i, part in enumerate(parts[:50]):  # First 50 parts
            stock_item = StockItem.objects.get(part=part)

            # Create some transaction history
            for j in range(3):
                if j % 2 == 0:
                    stock_item.add_stock(
                        quantity=20,
                        user=self.admin_user,
                        reason_project=f"Scale Project {j+1}",
                    )
                else:
                    stock_item.take_stock(
                        quantity=15,
                        user=self.lab_user,
                        reason_project=f"Scale Project {j+1}",
                    )

        # Test system performance with scaled data
        client = APIClient()
        client.force_authenticate(user=self.admin_user)

        # Test dashboard performance
        dashboard_url = reverse("api-dashboard-metrics")
        start_time = timezone.now()
        response = client.get(dashboard_url)
        end_time = timezone.now()

        response_time = (end_time - start_time).total_seconds()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLess(response_time, 2.0, f"Dashboard took {response_time:.2f}s")

        # Verify data accuracy
        dashboard_data = response.data
        self.assertEqual(dashboard_data["summary_stats"]["total_active_parts"], 100)

        # Test notification generation performance
        start_time = timezone.now()
        result = run_all_notification_checks()
        end_time = timezone.now()

        notification_time = (end_time - start_time).total_seconds()
        self.assertLess(
            notification_time, 5.0, f"Notifications took {notification_time:.2f}s"
        )

        print(
            f"Scale test completed: {len(parts)} parts, {response_time:.2f}s dashboard, {notification_time:.2f}s notifications"
        )
