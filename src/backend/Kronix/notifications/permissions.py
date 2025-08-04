"""Custom permission classes for Kronix LIMS role-based access control."""

from rest_framework import permissions
from django.contrib.auth.models import User, Group
from django.db.models import Q

from Kronix.permissions import OASTokenMixin
from users.permissions import check_user_role


class KronixLIMSPermission(OASTokenMixin, permissions.BasePermission):
    """Base permission class for Kronix LIMS role-based access control.

    This permission system implements two roles:
    - Admin: Full access to all features including user management and threshold configuration
    - User: Restricted to stock movements and viewing only
    """

    def has_permission(self, request, view):
        """Check if the user has permission to access the view."""
        user = request.user

        # Unauthenticated users have no access
        if not user or not user.is_authenticated:
            return False

        # Superusers always have full access
        if user.is_superuser:
            return True

        # Check if user is in Admin or User group
        if self.is_admin_user(user):
            return True
        elif self.is_regular_user(user):
            return self.check_user_permissions(request, view, user)
        else:
            # Users not in either group have no access
            return False

    def is_admin_user(self, user):
        """Check if user has Admin role (staff users or users in Admin group)."""
        return user.is_staff or user.groups.filter(name__iexact="admin").exists()

    def is_regular_user(self, user):
        """Check if user has User role (users in User group or default authenticated users)."""
        return user.groups.filter(name__iexact="user").exists() or not user.is_staff

    def check_user_permissions(self, request, view, user):
        """Check permissions for regular User role."""
        # User role can only perform safe methods (GET, HEAD, OPTIONS) and stock movements
        if request.method in permissions.SAFE_METHODS:
            return True

        # Allow stock-related operations for User role
        if hasattr(view, "get_permission_model"):
            model = view.get_permission_model()
            if model and model._meta.app_label == "stock":
                return True

        # Allow notification read operations
        if hasattr(view, "queryset") and hasattr(view.queryset, "model"):
            model = view.queryset.model
            if model.__name__ == "NotificationAlert" and request.method in [
                "GET",
                "PATCH",
            ]:
                return True

        return False

    def get_required_alternate_scopes(self, request, view):
        """Return the required scopes for the current request."""
        from users.oauth2_scopes import DEFAULT_READ

        return {
            "GET": [[DEFAULT_READ]],
            "POST": [[DEFAULT_READ]],
            "PUT": [[DEFAULT_READ]],
            "PATCH": [[DEFAULT_READ]],
            "DELETE": [[DEFAULT_READ]],
            "OPTIONS": [[DEFAULT_READ]],
        }


class AdminOnlyPermission(KronixLIMSPermission):
    """Permission class that only allows Admin users."""

    def has_permission(self, request, view):
        """Check if the user has admin permissions."""
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        return self.is_admin_user(user)


class UserManagementPermission(AdminOnlyPermission):
    """Permission class for user management endpoints - Admin only."""

    def has_permission(self, request, view):
        """Only Admin users can manage users."""
        return super().has_permission(request, view)


class ThresholdConfigurationPermission(AdminOnlyPermission):
    """Permission class for threshold configuration - Admin only."""

    def has_permission(self, request, view):
        """Only Admin users can configure thresholds."""
        return super().has_permission(request, view)


class StockMovementPermission(KronixLIMSPermission):
    """Permission class for stock movement operations."""

    def has_permission(self, request, view):
        """Both Admin and User roles can perform stock movements."""
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        # Both Admin and User roles can perform stock movements
        return self.is_admin_user(user) or self.is_regular_user(user)


class ViewOnlyPermission(KronixLIMSPermission):
    """Permission class for view-only operations."""

    def has_permission(self, request, view):
        """Allow view operations for both Admin and User roles."""
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        # Only allow safe methods for regular users
        if self.is_regular_user(user) and not self.is_admin_user(user):
            return request.method in permissions.SAFE_METHODS

        return self.is_admin_user(user) or self.is_regular_user(user)


class NotificationPermission(KronixLIMSPermission):
    """Permission class for notification management."""

    def has_permission(self, request, view):
        """Allow notification access for both Admin and User roles."""
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        # Both roles can view and mark notifications as read
        if request.method in ["GET", "PATCH", "POST"]:
            return self.is_admin_user(user) or self.is_regular_user(user)

        # Only Admin can delete notifications
        if request.method == "DELETE":
            return self.is_admin_user(user)

        return False


def setup_kronix_groups():
    """Set up the default Kronix LIMS user groups with appropriate permissions."""
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType
    from users.models import RuleSet
    from users.ruleset import RuleSetEnum

    # Create Admin group
    admin_group, created = Group.objects.get_or_create(name="Admin")
    if created:
        # Admin group gets full permissions
        admin_rulesets = [
            RuleSetEnum.ADMIN,
            RuleSetEnum.PART,
            RuleSetEnum.STOCK,
            RuleSetEnum.STOCK_LOCATION,
            RuleSetEnum.STOCKTAKE,
        ]

        for ruleset_name in admin_rulesets:
            ruleset, _ = RuleSet.objects.get_or_create(
                name=ruleset_name,
                group=admin_group,
                defaults={
                    "can_view": True,
                    "can_add": True,
                    "can_change": True,
                    "can_delete": True,
                },
            )

    # Create User group
    user_group, created = Group.objects.get_or_create(name="User")
    if created:
        # User group gets limited permissions
        user_rulesets = [
            (
                RuleSetEnum.PART,
                {
                    "can_view": True,
                    "can_add": False,
                    "can_change": False,
                    "can_delete": False,
                },
            ),
            (
                RuleSetEnum.STOCK,
                {
                    "can_view": True,
                    "can_add": True,
                    "can_change": True,
                    "can_delete": False,
                },
            ),
            (
                RuleSetEnum.STOCK_LOCATION,
                {
                    "can_view": True,
                    "can_add": False,
                    "can_change": False,
                    "can_delete": False,
                },
            ),
        ]

        for ruleset_name, permissions in user_rulesets:
            ruleset, _ = RuleSet.objects.get_or_create(
                name=ruleset_name, group=user_group, defaults=permissions
            )

    return admin_group, user_group


def assign_user_to_group(user, group_name):
    """Assign a user to a specific group."""
    try:
        group = Group.objects.get(name=group_name)
        user.groups.add(group)
        user.save()
        return True
    except Group.DoesNotExist:
        return False


def get_user_role(user):
    """Get the role of a user (Admin or User)."""
    if not user or not user.is_authenticated:
        return None

    if user.is_superuser or user.is_staff:
        return "Admin"

    if user.groups.filter(name__iexact="admin").exists():
        return "Admin"
    elif user.groups.filter(name__iexact="user").exists():
        return "User"
    else:
        return "User"  # Default to User role


def check_admin_permission(user):
    """Check if user has admin permissions."""
    if not user or not user.is_authenticated:
        return False

    return (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name__iexact="admin").exists()
    )


def check_user_permission(user):
    """Check if user has basic user permissions."""
    if not user or not user.is_authenticated:
        return False

    return (
        check_admin_permission(user) or user.groups.filter(name__iexact="user").exists()
    )
