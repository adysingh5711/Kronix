"""Optimized API views for Kronix LIMS notification system and dashboard metrics."""

from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q, F, Count, Sum, Case, When, IntegerField, Prefetch
from django.db.models.functions import TruncMonth
from django.core.cache import cache
from django.db import connection
from datetime import timedelta, datetime
from calendar import month_name
import hashlib
import json

from Kronix.api import ListCreateAPI, RetrieveUpdateDestroyAPI
from Kronixlters import KroKronixSet
from Kronixrmissions import RolePermission
from part.models import Part
from stock.models import StockTransaction, StockItem
from notifications.models import NotificationAlert
from notifications.serializers import (
    NotificationAlertSerializer,
    NotificationAlertBriefSerializer,
    NotificationStatsSerializer,
    DashboardMetricsSerializer,
    MarkNotificationReadSerializer,
)
from notifications.tasks import get_notification_statistics
from notifications.permissions import (
    KronixLIMSPermission,
    NotificationPermission,
    ViewOnlyPermission,
    AdminOnlyPermission,
)


def get_cache_key(prefix, user_id, **kwargs):
    """Generate a cache key for dashboard data."""
    key_data = {"user_id": user_id, **kwargs}
    key_string = json.dumps(key_data, sort_keys=True)
    key_hash = hashlib.md5(key_string.encode()).hexdigest()
    return f"KRONIX_dashboard_{prefix}_{key_hash}"


class OptimizedNotificationAlertList(ListCreateAPI):
    """Optimized API endpoint for listing and creating notification alerts."""

    serializer_class = NotificationAlertSerializer
    filterset_class = NotificationAlertFilter
    permission_classes = [NotificationPermission]

    def get_queryset(self):
        """Optimized queryset with proper select_related and prefetch_related."""
        # Use select_related for foreign keys to avoid N+1 queries
        queryset = NotificationAlert.objects.select_related(
            "part", "part__category", "user"
        ).prefetch_related(
            # Prefetch related stock items if needed
            Prefetch(
                "part__stock_items",
                queryset=StockItem.objects.select_related("location"),
            )
        )

        # Filter based on user permissions
        if not self.request.user.is_superuser:
            queryset = queryset.filter(Q(user=self.request.user) | Q(user=None))

        # Use database-level ordering for better performance
        return queryset.order_by("-created_date", "-severity")

    def get_serializer_class(self):
        """Use brief serializer for list view to reduce data transfer."""
        if self.request.method == "GET" and not self.kwargs.get("pk"):
            return NotificationAlertBriefSerializer
        return NotificationAlertSerializer


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def optimized_dashboard_metrics(request):
    """Optimized dashboard metrics with caching and efficient queries."""
    try:
        # Get parameters
        months_back = int(request.GET.get("months", 12))
        user_id = request.user.id
        is_superuser = request.user.is_superuser

        # Generate cache key
        cache_key = get_cache_key(
            "metrics", user_id, months_back=months_back, is_superuser=is_superuser
        )

        # Try to get from cache first (cache for 5 minutes)
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        start_date = timezone.now() - timedelta(days=months_back * 30)

        # 1. Optimized monthly transaction data using raw SQL for better performance
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT 
                    DATE_TRUNC('month', transaction_date) as month,
                    COUNT(CASE WHEN movement_type = 'Inward' THEN 1 END) as inward_count,
                    COALESCE(SUM(CASE WHEN movement_type = 'Inward' THEN quantity_changed END), 0) as inward_quantity,
                    COUNT(CASE WHEN movement_type = 'Outward' THEN 1 END) as outward_count,
                    COALESCE(SUM(CASE WHEN movement_type = 'Outward' THEN quantity_changed END), 0) as outward_quantity
                FROM stock_stocktransaction 
                WHERE transaction_date >= %s
                GROUP BY DATE_TRUNC('month', transaction_date)
                ORDER BY month
            """,
                [start_date],
            )

            monthly_data = cursor.fetchall()

        # Format monthly data
        monthly_inward = []
        monthly_outward = []

        for row in monthly_data:
            month_date = row[0]
            month_str = month_date.strftime("%Y-%m")
            month_name_str = month_date.strftime("%B %Y")

            monthly_inward.append(
                {
                    "month": month_str,
                    "month_name": month_name_str,
                    "count": row[1] or 0,
                    "quantity": row[2] or 0,
                }
            )

            monthly_outward.append(
                {
                    "month": month_str,
                    "month_name": month_name_str,
                    "count": row[3] or 0,
                    "quantity": row[4] or 0,
                }
            )

        # 2. Optimized low stock query using database indexes
        low_stock_query = """
            SELECT 
                p.id,
                p.name,
                p.description,
                p."IPN",
                p.total_stock,
                p.critical_low_threshold,
                pc.name as category_name,
                p.datasheet_link
            FROM part_part p
            LEFT JOIN part_partcategory pc ON p.category_id = pc.id
            WHERE p.active = true 
                AND p.critical_low_threshold > 0 
                AND p.total_stock < p.critical_low_threshold
            ORDER BY (p.critical_low_threshold - p.total_stock) DESC
        """

        with connection.cursor() as cursor:
            cursor.execute(low_stock_query)
            low_stock_data = cursor.fetchall()

        low_stock_items = []
        for row in low_stock_data:
            low_stock_items.append(
                {
                    "part_id": row[0],
                    "part_name": row[1],
                    "part_description": row[2],
                    "part_ipn": row[3],
                    "current_stock": row[4],
                    "critical_threshold": row[5],
                    "stock_deficit": row[5] - row[4],
                    "category_name": row[6],
                    "datasheet_link": row[7],
                }
            )

        # 3. Optimized old stock query
        three_months_ago = timezone.now() - timedelta(days=90)

        old_stock_query = """
            SELECT 
                p.id,
                p.name,
                p.description,
                p."IPN",
                p.total_stock,
                p.last_outward_date,
                p.creation_date,
                pc.name as category_name,
                p.datasheet_link,
                CASE 
                    WHEN p.last_outward_date IS NOT NULL THEN 
                        EXTRACT(DAYS FROM (NOW() - p.last_outward_date))
                    ELSE 
                        EXTRACT(DAYS FROM (NOW() - p.creation_date))
                END as days_since_movement
            FROM part_part p
            LEFT JOIN part_partcategory pc ON p.category_id = pc.id
            WHERE p.active = true 
                AND p.total_stock > 0
                AND (
                    (p.last_outward_date IS NOT NULL AND p.last_outward_date < %s)
                    OR 
                    (p.last_outward_date IS NULL AND p.creation_date < %s)
                )
            ORDER BY days_since_movement DESC
        """

        with connection.cursor() as cursor:
            cursor.execute(old_stock_query, [three_months_ago, three_months_ago.date()])
            old_stock_data = cursor.fetchall()

        old_stock_items = []
        for row in old_stock_data:
            days_since_movement = int(row[9])
            if days_since_movement >= 90:
                old_stock_items.append(
                    {
                        "part_id": row[0],
                        "part_name": row[1],
                        "part_description": row[2],
                        "part_ipn": row[3],
                        "current_stock": row[4],
                        "last_outward_date": row[5],
                        "days_since_movement": days_since_movement,
                        "category_name": row[7],
                        "datasheet_link": row[8],
                    }
                )

        # 4. Optimized summary statistics using single queries
        with connection.cursor() as cursor:
            # Get all summary stats in one query
            cursor.execute(
                """
                SELECT 
                    (SELECT COUNT(*) FROM part_part WHERE active = true) as total_parts,
                    (SELECT COUNT(*) FROM stock_stocktransaction) as total_transactions,
                    (SELECT COUNT(*) FROM stock_stocktransaction 
                     WHERE transaction_date >= %s) as recent_transactions
            """,
                [timezone.now() - timedelta(days=30)],
            )

            stats_row = cursor.fetchone()
            total_parts = stats_row[0]
            total_transactions = stats_row[1]
            recent_transactions = stats_row[2]

        summary_stats = {
            "total_active_parts": total_parts,
            "low_stock_count": len(low_stock_items),
            "old_stock_count": len(old_stock_items),
            "total_transactions": total_transactions,
            "recent_transactions_30d": recent_transactions,
            "low_stock_percentage": (
                round((len(low_stock_items) / total_parts * 100), 2)
                if total_parts > 0
                else 0
            ),
            "old_stock_percentage": (
                round((len(old_stock_items) / total_parts * 100), 2)
                if total_parts > 0
                else 0
            ),
        }

        # Compile response
        metrics = {
            "timestamp": timezone.now(),
            "monthly_inward": monthly_inward,
            "monthly_outward": monthly_outward,
            "low_stock_items": low_stock_items,
            "old_stock_items": old_stock_items,
            "summary_stats": summary_stats,
        }

        # Cache the result for 5 minutes
        cache.set(cache_key, metrics, 300)

        serializer = DashboardMetricsSerializer(metrics)
        return Response(serializer.data)

    except Exception as e:
        return Response(
            {"error": f"Failed to generate dashboard metrics: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def optimized_notification_statistics(request):
    """Optimized notification statistics with caching."""
    user_id = request.user.id
    is_superuser = request.user.is_superuser

    cache_key = get_cache_key("stats", user_id, is_superuser=is_superuser)

    # Try cache first (cache for 2 minutes)
    cached_stats = cache.get(cache_key)
    if cached_stats:
        return Response(cached_stats)

    # Use raw SQL for better performance
    if is_superuser:
        # Admin sees all notifications
        stats_query = """
            SELECT 
                alert_type,
                severity,
                COUNT(*) as total,
                COUNT(CASE WHEN is_read = false THEN 1 END) as unread
            FROM notifications_notificationalert
            GROUP BY alert_type, severity
        """
        params = []
    else:
        # Regular user sees only their notifications and global ones
        stats_query = """
            SELECT 
                alert_type,
                severity,
                COUNT(*) as total,
                COUNT(CASE WHEN is_read = false THEN 1 END) as unread
            FROM notifications_notificationalert
            WHERE user_id = %s OR user_id IS NULL
            GROUP BY alert_type, severity
        """
        params = [user_id]

    with connection.cursor() as cursor:
        cursor.execute(stats_query, params)
        stats_data = cursor.fetchall()

    # Initialize stats structure
    stats = {
        "timestamp": timezone.now(),
        "total_alerts": 0,
        "unread_alerts": 0,
        "alerts_by_type": {},
        "alerts_by_severity": {},
        "recent_alerts": 0,
    }

    # Initialize type and severity dictionaries
    for alert_type, _ in NotificationAlert.ALERT_TYPES:
        stats["alerts_by_type"][alert_type] = {"total": 0, "unread": 0}

    for severity, _ in NotificationAlert.SEVERITY_LEVELS:
        stats["alerts_by_severity"][severity] = {"total": 0, "unread": 0}

    # Process query results
    for row in stats_data:
        alert_type, severity, total, unread = row

        stats["total_alerts"] += total
        stats["unread_alerts"] += unread

        if alert_type in stats["alerts_by_type"]:
            stats["alerts_by_type"][alert_type]["total"] += total
            stats["alerts_by_type"][alert_type]["unread"] += unread

        if severity in stats["alerts_by_severity"]:
            stats["alerts_by_severity"][severity]["total"] += total
            stats["alerts_by_severity"][severity]["unread"] += unread

    # Get recent alerts count
    recent_query = """
        SELECT COUNT(*) 
        FROM notifications_notificationalert 
        WHERE created_date >= %s
    """
    recent_params = [timezone.now() - timedelta(days=7)]

    if not is_superuser:
        recent_query += " AND (user_id = %s OR user_id IS NULL)"
        recent_params.append(user_id)

    with connection.cursor() as cursor:
        cursor.execute(recent_query, recent_params)
        stats["recent_alerts"] = cursor.fetchone()[0]

    # Cache for 2 minutes
    cache.set(cache_key, stats, 120)

    serializer = NotificationStatsSerializer(stats)
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def optimized_unread_notification_count(request):
    """Optimized unread notification count with caching."""
    user_id = request.user.id
    is_superuser = request.user.is_superuser

    cache_key = get_cache_key("unread_count", user_id, is_superuser=is_superuser)

    # Try cache first (cache for 1 minute)
    cached_count = cache.get(cache_key)
    if cached_count is not None:
        return Response({"unread_count": cached_count, "timestamp": timezone.now()})

    # Use optimized query
    if is_superuser:
        count_query = (
            "SELECT COUNT(*) FROM notifications_notificationalert WHERE is_read = false"
        )
        params = []
    else:
        count_query = """
            SELECT COUNT(*) 
            FROM notifications_notificationalert 
            WHERE is_read = false AND (user_id = %s OR user_id IS NULL)
        """
        params = [user_id]

    with connection.cursor() as cursor:
        cursor.execute(count_query, params)
        count = cursor.fetchone()[0]

    # Cache for 1 minute
    cache.set(cache_key, count, 60)

    return Response({"unread_count": count, "timestamp": timezone.now()})


def invalidate_dashboard_cache(user_id=None):
    """Invalidate dashboard cache when data changes."""
    if user_id:
        # Invalidate specific user's cache
        cache_patterns = [
            f"KRONIX_dashboard_metrics_*{user_id}*",
            f"KRONIX_dashboard_stats_*{user_id}*",
            f"KRONIX_dashboard_unread_count_*{user_id}*",
        ]
    else:
        # Invalidate all dashboard caches
        cache_patterns = [
            "KRONIX_dashboard_*",
        ]

    # Note: This is a simplified cache invalidation
    # In production, you might want to use cache versioning or more sophisticated invalidation
    for pattern in cache_patterns:
        cache.delete_many(cache.keys(pattern))


# Signal handlers to invalidate cache when data changes
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


@receiver(post_save, sender=StockTransaction)
@receiver(post_delete, sender=StockTransaction)
def invalidate_transaction_cache(sender, **kwargs):
    """Invalidate cache when stock transactions change."""
    invalidate_dashboard_cache()


@receiver(post_save, sender=NotificationAlert)
@receiver(post_delete, sender=NotificationAlert)
def invalidate_notification_cache(sender, instance, **kwargs):
    """Invalidate cache when notifications change."""
    # Invalidate for specific user if it's a user-specific notification
    if hasattr(instance, "user") and instance.user:
        invalidate_dashboard_cache(instance.user.id)
    else:
        # Global notification affects all users
        invalidate_dashboard_cache()


@receiver(post_save, sender=Part)
def invalidate_part_cache(sender, instance, **kwargs):
    """Invalidate cache when parts change (affects stock calculations)."""
    # Only invalidate if fields that affect dashboard changed
    if hasattr(instance, "_state") and instance._state.adding:
        # New part added
        invalidate_dashboard_cache()
    else:
        # Check if relevant fields changed
        relevant_fields = [
            "active",
            "total_stock",
            "critical_low_threshold",
            "last_outward_date",
        ]
        if any(
            field in kwargs.get("update_fields", relevant_fields)
            for field in relevant_fields
        ):
            invalidate_dashboard_cache()


class OptimizedDashboardQueryManager:
    """Manager class for optimized dashboard queries."""

    @staticmethod
    def get_low_stock_parts_optimized():
        """Get low stock parts using optimized query."""
        return (
            Part.objects.filter(
                active=True,
                critical_low_threshold__gt=0,
                total_stock__lt=F("critical_low_threshold"),
            )
            .select_related("category")
            .only(
                "id",
                "name",
                "description",
                "IPN",
                "total_stock",
                "critical_low_threshold",
                "datasheet_link",
                "category__name",
            )
        )

    @staticmethod
    def get_old_stock_parts_optimized(days_threshold=90):
        """Get old stock parts using optimized query."""
        cutoff_date = timezone.now() - timedelta(days=days_threshold)

        return (
            Part.objects.filter(active=True, total_stock__gt=0)
            .filter(
                Q(last_outward_date__lt=cutoff_date)
                | Q(
                    last_outward_date__isnull=True, creation_date__lt=cutoff_date.date()
                )
            )
            .select_related("category")
            .only(
                "id",
                "name",
                "description",
                "IPN",
                "total_stock",
                "last_outward_date",
                "creation_date",
                "datasheet_link",
                "category__name",
            )
        )

    @staticmethod
    def get_monthly_transactions_optimized(months_back=12):
        """Get monthly transaction data using optimized query."""
        start_date = timezone.now() - timedelta(days=months_back * 30)

        return (
            StockTransaction.objects.filter(transaction_date__gte=start_date)
            .extra(
                select={
                    "month": "DATE_TRUNC('month', transaction_date)",
                }
            )
            .values("month")
            .annotate(
                inward_count=Count(
                    Case(
                        When(movement_type="Inward", then=1),
                        output_field=IntegerField(),
                    )
                ),
                inward_quantity=Sum(
                    Case(
                        When(movement_type="Inward", then="quantity_changed"),
                        output_field=IntegerField(),
                    )
                ),
                outward_count=Count(
                    Case(
                        When(movement_type="Outward", then=1),
                        output_field=IntegerField(),
                    )
                ),
                outward_quantity=Sum(
                    Case(
                        When(movement_type="Outward", then="quantity_changed"),
                        output_field=IntegerField(),
                    )
                ),
            )
            .order_by("month")
        )
