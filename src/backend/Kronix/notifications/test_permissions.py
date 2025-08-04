"""Tests for Kronix LIMS role-based access control permissions."""

from django.test import TestCase
from django.contrib.auth.models import User, Group
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction
from notifications.models import NotificationAlert
from notifications.permissions import (
    setup_kronix_groups,
    assign_user_to_group,
    get_user_role,
    check_admin_permission,
    check_user_permission,
    KronixLIMSPermission,
    AdminOnlyPermission,
    NotificationPermission,
    ViewOnlyPermission,
)


class KronixPermissionSystemTest(TestCase):
    """Test cases for the Kronix LIMS permission system."""

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()

        # Set up groups
        self.admin_group, self.user_group = setup_kronix_groups()

        # Create users
        self.superuser = User.objects.create_user(
            username="superuser",
            email="super@test.com",
            password="testpass123",
            is_superuser=True,
        )

        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="testpass123",
            is_staff=True,
        )

        self.regular_user = User.objects.create_user(
            username="user", email="user@test.com", password="testpass123"
        )

        self.no_group_user = User.objects.create_user(
            username="nogroup", email="nogroup@test.com", password="testpass123"
        )

        # Assign users to groups
        assign_user_to_group(self.admin_user, "Admin")
        assign_user_to_group(self.regular_user, "User")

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

        self.notification = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Test notification",
            severity="high",
        )

    def test_setup_kronix_groups(self):
        """Test that Kronix groups are set up correctly."""
        admin_group = Group.objects.get(name="Admin")
        user_group = Group.objects.get(name="User")

        self.assertIsNotNone(admin_group)
        self.assertIsNotNone(user_group)

        # Check that rulesets were created
        self.assertTrue(admin_group.rule_sets.exists())
        self.assertTrue(user_group.rule_sets.exists())

    def test_assign_user_to_group(self):
        """Test user group assignment."""
        test_user = User.objects.create_user(
            username="testuser", email="test@test.com", password="testpass123"
        )

        # Assign to Admin group
        result = assign_user_to_group(test_user, "Admin")
        self.assertTrue(result)
        self.assertTrue(test_user.groups.filter(name="Admin").exists())

        # Assign to User group
        result = assign_user_to_group(test_user, "User")
        self.assertTrue(result)
        self.assertTrue(test_user.groups.filter(name="User").exists())

        # Try to assign to non-existent group
        result = assign_user_to_group(test_user, "NonExistent")
        self.assertFalse(result)

    def test_get_user_role(self):
        """Test user role detection."""
        self.assertEqual(get_user_role(self.superuser), "Admin")
        self.assertEqual(get_user_role(self.admin_user), "Admin")
        self.assertEqual(get_user_role(self.regular_user), "User")
        self.assertEqual(get_user_role(self.no_group_user), "User")  # Default to User
        self.assertIsNone(get_user_role(None))

    def test_check_admin_permission(self):
        """Test admin permission checking."""
        self.assertTrue(check_admin_permission(self.superuser))
        self.assertTrue(check_admin_permission(self.admin_user))
        self.assertFalse(check_admin_permission(self.regular_user))
        self.assertFalse(check_admin_permission(self.no_group_user))
        self.assertFalse(check_admin_permission(None))

    def test_check_user_permission(self):
        """Test user permission checking."""
        self.assertTrue(check_user_permission(self.superuser))
        self.assertTrue(check_user_permission(self.admin_user))
        self.assertTrue(check_user_permission(self.regular_user))
        self.assertFalse(check_user_permission(self.no_group_user))
        self.assertFalse(check_user_permission(None))


class KronixPermissionClassTest(TestCase):
    """Test cases for Kronix permission classes."""

    def setUp(self):
        """Set up test data."""
        self.admin_group, self.user_group = setup_kronix_groups()

        self.superuser = User.objects.create_user(
            username="superuser",
            email="super@test.com",
            password="testpass123",
            is_superuser=True,
        )

        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="testpass123",
            is_staff=True,
        )

        self.regular_user = User.objects.create_user(
            username="user", email="user@test.com", password="testpass123"
        )

        assign_user_to_group(self.admin_user, "Admin")
        assign_user_to_group(self.regular_user, "User")

    def test_kronix_lims_permission(self):
        """Test KronixLIMSPermission class."""
        permission = KronixLIMSPermission()

        # Mock request and view objects
        class MockRequest:
            def __init__(self, user, method="GET"):
                self.user = user
                self.method = method

        class MockView:
            pass

        request_get = MockRequest(self.regular_user, "GET")
        request_post = MockRequest(self.regular_user, "POST")
        view = MockView()

        # Regular user should have GET access
        self.assertTrue(permission.has_permission(request_get, view))

        # Regular user should not have POST access to non-stock operations
        self.assertFalse(permission.has_permission(request_post, view))

        # Admin user should have full access
        admin_request = MockRequest(self.admin_user, "POST")
        self.assertTrue(permission.has_permission(admin_request, view))

        # Superuser should have full access
        super_request = MockRequest(self.superuser, "DELETE")
        self.assertTrue(permission.has_permission(super_request, view))

    def test_admin_only_permission(self):
        """Test AdminOnlyPermission class."""
        permission = AdminOnlyPermission()

        class MockRequest:
            def __init__(self, user):
                self.user = user

        class MockView:
            pass

        view = MockView()

        # Only admin and superuser should have access
        self.assertTrue(permission.has_permission(MockRequest(self.superuser), view))
        self.assertTrue(permission.has_permission(MockRequest(self.admin_user), view))
        self.assertFalse(
            permission.has_permission(MockRequest(self.regular_user), view)
        )

    def test_view_only_permission(self):
        """Test ViewOnlyPermission class."""
        permission = ViewOnlyPermission()

        class MockRequest:
            def __init__(self, user, method="GET"):
                self.user = user
                self.method = method

        class MockView:
            pass

        view = MockView()

        # Regular user should have GET access
        self.assertTrue(
            permission.has_permission(MockRequest(self.regular_user, "GET"), view)
        )

        # Regular user should not have POST access
        self.assertFalse(
            permission.has_permission(MockRequest(self.regular_user, "POST"), view)
        )

        # Admin user should have full access
        self.assertTrue(
            permission.has_permission(MockRequest(self.admin_user, "POST"), view)
        )


class APIPermissionIntegrationTest(TestCase):
    """Integration tests for API endpoint permissions."""

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()

        # Set up groups
        self.admin_group, self.user_group = setup_kronix_groups()

        # Create users
        self.superuser = User.objects.create_user(
            username="superuser",
            email="super@test.com",
            password="testpass123",
            is_superuser=True,
        )

        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="testpass123",
            is_staff=True,
        )

        self.regular_user = User.objects.create_user(
            username="user", email="user@test.com", password="testpass123"
        )

        self.no_group_user = User.objects.create_user(
            username="nogroup", email="nogroup@test.com", password="testpass123"
        )

        # Assign users to groups
        assign_user_to_group(self.admin_user, "Admin")
        assign_user_to_group(self.regular_user, "User")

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

        self.notification = NotificationAlert.objects.create(
            part=self.part,
            alert_type="low_stock",
            message="Test notification",
            severity="high",
        )

    def test_notification_list_permissions(self):
        """Test notification list endpoint permissions."""
        url = reverse("api-notification-list")

        # Unauthenticated access should be denied
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user should have access
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Admin user should have access
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Superuser should have access
        self.client.force_authenticate(user=self.superuser)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_dashboard_metrics_permissions(self):
        """Test dashboard metrics endpoint permissions."""
        url = reverse("api-dashboard-metrics")

        # Unauthenticated access should be denied
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user should have read access
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Admin user should have access
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_notification_mark_read_permissions(self):
        """Test notification mark as read endpoint permissions."""
        url = reverse("api-notification-mark-read")
        data = {"notification_ids": [self.notification.id]}

        # Unauthenticated access should be denied
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user should be able to mark notifications as read
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Admin user should be able to mark notifications as read
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_notification_dismiss_permissions(self):
        """Test notification dismiss endpoint permissions."""
        url = reverse("api-notification-dismiss", kwargs={"pk": self.notification.id})

        # Unauthenticated access should be denied
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user should be able to dismiss notifications
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_without_group_access(self):
        """Test that users without groups have limited access."""
        url = reverse("api-notification-list")

        # User without group should have limited access
        self.client.force_authenticate(user=self.no_group_user)
        response = self.client.get(url)
        # This should still work as we default to User role
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_role_based_filtering(self):
        """Test that users only see appropriate notifications."""
        # Create user-specific notification
        user_notification = NotificationAlert.objects.create(
            part=self.part,
            alert_type="old_stock",
            message="User-specific notification",
            severity="medium",
            user=self.regular_user,
        )

        # Create admin-specific notification
        admin_notification = NotificationAlert.objects.create(
            part=self.part,
            alert_type="system",
            message="Admin-specific notification",
            severity="critical",
            user=self.admin_user,
        )

        url = reverse("api-notification-list")

        # Regular user should see global and their own notifications
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        notification_ids = [alert["id"] for alert in response.data["results"]]
        self.assertIn(self.notification.id, notification_ids)  # Global notification
        self.assertIn(user_notification.id, notification_ids)  # Their own notification
        self.assertNotIn(
            admin_notification.id, notification_ids
        )  # Not admin notification

        # Admin user should see all notifications (if superuser)
        self.client.force_authenticate(user=self.superuser)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        notification_ids = [alert["id"] for alert in response.data["results"]]
        self.assertIn(self.notification.id, notification_ids)
        self.assertIn(user_notification.id, notification_ids)
        self.assertIn(admin_notification.id, notification_ids)


class PermissionMiddlewareTest(TestCase):
    """Test cases for permission middleware and decorators."""

    def setUp(self):
        """Set up test data."""
        self.admin_group, self.user_group = setup_kronix_groups()

        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="testpass123",
            is_staff=True,
        )

        self.regular_user = User.objects.create_user(
            username="user", email="user@test.com", password="testpass123"
        )

        assign_user_to_group(self.admin_user, "Admin")
        assign_user_to_group(self.regular_user, "User")

    def test_permission_inheritance(self):
        """Test that permission classes inherit correctly."""
        # Test that AdminOnlyPermission inherits from KronixLIMSPermission
        self.assertTrue(issubclass(AdminOnlyPermission, KronixLIMSPermission))

        # Test that NotificationPermission inherits from KronixLIMSPermission
        self.assertTrue(issubclass(NotificationPermission, KronixLIMSPermission))

        # Test that ViewOnlyPermission inherits from KronixLIMSPermission
        self.assertTrue(issubclass(ViewOnlyPermission, KronixLIMSPermission))

    def test_permission_method_overrides(self):
        """Test that permission methods are properly overridden."""
        admin_permission = AdminOnlyPermission()
        view_permission = ViewOnlyPermission()
        notification_permission = NotificationPermission()

        # All should have has_permission method
        self.assertTrue(hasattr(admin_permission, "has_permission"))
        self.assertTrue(hasattr(view_permission, "has_permission"))
        self.assertTrue(hasattr(notification_permission, "has_permission"))

        # All should have get_required_alternate_scopes method
        self.assertTrue(hasattr(admin_permission, "get_required_alternate_scopes"))
        self.assertTrue(hasattr(view_permission, "get_required_alternate_scopes"))
        self.assertTrue(
            hasattr(notification_permission, "get_required_alternate_scopes")
        )
