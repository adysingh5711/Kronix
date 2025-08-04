"""
Feature configuration module for Kronix LIMS customization.

This module provides role-based feature visibility control to hide or disable
non-essential Kronixatures for different user roles.
"""

from django.contrib.auth.models import User
from typing import Dict, List, Any


class FeatureConfig:
    """Configuration class for managing feature visibility based on user roles."""

    # Define features that should be hidden for User role (non-admin users)
    HIDDEN_FEATURES_FOR_USER_ROLE = {
        "navigation_tabs": [
            "manufacturing",  # Hide build orders and manufacturing
            "purchasing",  # Hide advanced purchasing workflows
            "sales",  # Hide sales orders and customer management
        ],
        "part_features": [
            "bom_management",  # Hide BOM creation and management
            "supplier_parts",  # Hide supplier part management
            "manufacturer_parts",  # Hide manufacturer part management
            "part_categories",  # Simplify part category management
        ],
        "stock_features": [
            "build_orders",  # Hide build order creation
            "stock_ownership",  # Hide ownership controls
            "advanced_tracking",  # Hide complex tracking features
        ],
        "admin_features": [
            "user_management",  # Hide user management
            "system_settings",  # Hide system configuration
            "plugin_management",  # Hide plugin configuration
        ],
    }

    # Define simplified navigation for User role
    USER_ROLE_NAVIGATION = [
        {
            "name": "home",
            "title": "Dashboard",
            "icon": "IconDashboard",
            "visible": True,
        },
        {
            "name": "kronix-dashboard",
            "title": "LIMS Dashboard",
            "icon": "IconDashboard",
            "visible": True,
        },
        {
            "name": "part",
            "title": "Parts",
            "icon": "IconBox",
            "visible": True,
            "simplified": True,  # Show simplified part interface
        },
        {
            "name": "stock",
            "title": "Stock",
            "icon": "IconPackages",
            "visible": True,
            "simplified": True,  # Show simplified stock interface
        },
    ]

    @staticmethod
    def is_feature_visible(
        user: User, feature_category: str, feature_name: str
    ) -> bool:
        """
        Check if a feature should be visible for the given user.

        Args:
            user: Django User instance
            feature_category: Category of the feature (e.g., 'navigation_tabs')
            feature_name: Name of the specific feature

        Returns:
            bool: True if feature should be visible, False otherwise
        """
        # Admin users (staff/superuser) can see all features
        if user.is_staff or user.is_superuser:
            return True

        # Check if feature is in the hidden list for regular users
        hidden_features = FeatureConfig.HIDDEN_FEATURES_FOR_USER_ROLE.get(
            feature_category, []
        )
        return feature_name not in hidden_features

    @staticmethod
    def get_navigation_config(user: User) -> List[Dict[str, Any]]:
        """
        Get navigation configuration based on user role.

        Args:
            user: Django User instance

        Returns:
            List of navigation items configured for the user's role
        """
        if user.is_staff or user.is_superuser:
            # Admin users get full navigation - return None to use default
            return None

        # Return simplified navigation for regular users
        return FeatureConfig.USER_ROLE_NAVIGATION

    @staticmethod
    def should_simplify_interface(user: User, interface_name: str) -> bool:
        """
        Check if an interface should be simplified for the user.

        Args:
            user: Django User instance
            interface_name: Name of the interface to check

        Returns:
            bool: True if interface should be simplified
        """
        # Admin users get full interface
        if user.is_staff or user.is_superuser:
            return False

        # Simplify interfaces for regular users
        simplified_interfaces = ["part", "stock", "dashboard"]
        return interface_name in simplified_interfaces


def get_user_feature_config(user: User) -> Dict[str, Any]:
    """
    Get complete feature configuration for a user.

    Args:
        user: Django User instance

    Returns:
        Dictionary containing feature configuration
    """
    return {
        "navigation": FeatureConfig.get_navigation_config(user),
        "simplified_interfaces": {
            "part": FeatureConfig.should_simplify_interface(user, "part"),
            "stock": FeatureConfig.should_simplify_interface(user, "stock"),
            "dashboard": FeatureConfig.should_simplify_interface(user, "dashboard"),
        },
        "hidden_features": (
            FeatureConfig.HIDDEN_FEATURES_FOR_USER_ROLE
            if not (user.is_staff or user.is_superuser)
            else {}
        ),
        "is_admin": user.is_staff or user.is_superuser,
    }
