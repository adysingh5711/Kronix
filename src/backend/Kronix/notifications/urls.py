"""URL patterns for Kronix LIMS notification API endpoints."""

from django.urls import path, include
from rest_framework.urlpatterns import format_suffix_patterns

from notifications import api


# API URL patterns
api_urls = [
    # Notification management endpoints
    path(
        "notifications/",
        api.NotificationAlertList.as_view(),
        name="api-notification-list",
    ),
    path(
        "notifications/<int:pk>/",
        api.NotificationAlertDetail.as_view(),
        name="api-notification-detail",
    ),
    path(
        "notifications/mark-read/",
        api.mark_notifications_read,
        name="api-notification-mark-read",
    ),
    path(
        "notifications/mark-all-read/",
        api.mark_all_notifications_read,
        name="api-notification-mark-all-read",
    ),
    path(
        "notifications/statistics/",
        api.notification_statistics,
        name="api-notification-statistics",
    ),
    path(
        "notifications/unread-count/",
        api.unread_notification_count,
        name="api-notification-unread-count",
    ),
    path(
        "notifications/recent/",
        api.recent_notifications,
        name="api-notification-recent",
    ),
    path(
        "notifications/<int:pk>/dismiss/",
        api.dismiss_notification,
        name="api-notification-dismiss",
    ),
    # Dashboard metrics endpoints
    path("dashboard/metrics/", api.dashboard_metrics, name="api-dashboard-metrics"),
]

# Format suffix patterns for API endpoints
api_urls = format_suffix_patterns(api_urls)

urlpatterns = [
    path("api/", include(api_urls)),
]
