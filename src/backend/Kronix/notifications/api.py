"""API views for Kronix LIMS notification system and dashboard metrics."""

from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q, F, Count, Sum, Case, When, IntegerField
from django.db.models.functions import TruncMonth
from datetime import timedelta, datetime
from calendar import month_name

from Kronix.api import ListCreateAPI, RetrieveUpdateDestroyAPI
from KRONIXrs import KroKroKRONIX
from KRONIXssions import RolePermission
from part.models import Part
from stock.models import StockTransaction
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


class NotificationAlertFilter(KRONIXSet):
    """Custom filterset for NotificationAlert API."""

    class Meta:
        """Filter meta options."""

        model = NotificationAlert
        fields = [
            "alert_type",
            "severity",
            "is_read",
            "part",
            "user",
        ]


class NotificationAlertList(ListCreateAPI):
    """API endpoint for listing and creating notification alerts."""

    queryset = NotificationAlert.objects.all()
    serializer_class = NotificationAlertSerializer
    filterset_class = NotificationAlertFilter
    permission_classes = [NotificationPermission]

    def get_queryset(self):
        """Filter queryset based on user permissions and preferences."""
        queryset = super().get_queryset()

        # If user is not superuser, only show alerts for them or global alerts
        if not self.request.user.is_superuser:
            queryset = queryset.filter(Q(user=self.request.user) | Q(user=None))

        return queryset.select_related("part", "user", "part__category").order_by(
            "-created_date", "-severity"
        )

    def get_serializer_class(self):
        """Use brief serializer for list view."""
        if self.request.method == "GET" and not self.kwargs.get("pk"):
            return NotificationAlertBriefSerializer
        return NotificationAlertSerializer


class NotificationAlertDetail(RetrieveUpdateDestroyAPI):
    """API endpoint for notification alert details."""

    queryset = NotificationAlert.objects.all()
    serializer_class = NotificationAlertSerializer
    permission_classes = [NotificationPermission]

    def get_queryset(self):
        """Filter queryset based on user permissions."""
        queryset = super().get_queryset()

        # If user is not superuser, only show alerts for them or global alerts
        if not self.request.user.is_superuser:
            queryset = queryset.filter(Q(user=self.request.user) | Q(user=None))

        return queryset.select_related("part", "user", "part__category")


@api_view(["POST"])
@permission_classes([NotificationPermission])
def mark_notifications_read(request):
    """Mark multiple notifications as read."""
    serializer = MarkNotificationReadSerializer(data=request.data)

    if serializer.is_valid():
        notification_ids = serializer.validated_data["notification_ids"]

        # Filter notifications based on user permissions
        queryset = NotificationAlert.objects.filter(id__in=notification_ids)

        if not request.user.is_superuser:
            queryset = queryset.filter(Q(user=request.user) | Q(user=None))

        # Mark as read
        updated_count = queryset.update(is_read=True)

        return Response(
            {
                "success": True,
                "updated_count": updated_count,
                "message": f"{updated_count} notification(s) marked as read",
            }
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([NotificationPermission])
def mark_all_notifications_read(request):
    """Mark all unread notifications as read for the current user."""
    # Filter notifications based on user permissions
    queryset = NotificationAlert.objects.filter(is_read=False)

    if not request.user.is_superuser:
        queryset = queryset.filter(Q(user=request.user) | Q(user=None))

    # Mark as read
    updated_count = queryset.update(is_read=True)

    return Response(
        {
            "success": True,
            "updated_count": updated_count,
            "message": f"{updated_count} notification(s) marked as read",
        }
    )


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def notification_statistics(request):
    """Get notification statistics."""
    stats = get_notification_statistics()

    # Filter stats for non-superusers
    if not request.user.is_superuser:
        # Recalculate stats for user-specific notifications
        user_queryset = NotificationAlert.objects.filter(
            Q(user=request.user) | Q(user=None)
        )

        stats["total_alerts"] = user_queryset.count()
        stats["unread_alerts"] = user_queryset.filter(is_read=False).count()
        stats["recent_alerts"] = user_queryset.filter(
            created_date__gte=timezone.now() - timedelta(days=7)
        ).count()

        # Recalculate type and severity breakdowns
        for alert_type, _ in NotificationAlert.ALERT_TYPES:
            type_queryset = user_queryset.filter(alert_type=alert_type)
            stats["alerts_by_type"][alert_type] = {
                "total": type_queryset.count(),
                "unread": type_queryset.filter(is_read=False).count(),
            }

        for severity, _ in NotificationAlert.SEVERITY_LEVELS:
            severity_queryset = user_queryset.filter(severity=severity)
            stats["alerts_by_severity"][severity] = {
                "total": severity_queryset.count(),
                "unread": severity_queryset.filter(is_read=False).count(),
            }

    serializer = NotificationStatsSerializer(stats)
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def dashboard_metrics(request):
    """Get comprehensive dashboard metrics."""
    try:
        # Get date range (default to last 12 months)
        months_back = int(request.GET.get("months", 12))
        start_date = timezone.now() - timedelta(days=months_back * 30)

        # 1. Monthly transaction data
        monthly_data = (
            StockTransaction.objects.filter(transaction_date__gte=start_date)
            .annotate(month=TruncMonth("transaction_date"))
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

        # Format monthly data
        monthly_inward = []
        monthly_outward = []

        for data in monthly_data:
            month_str = data["month"].strftime("%Y-%m")
            month_name_str = data["month"].strftime("%B %Y")

            monthly_inward.append(
                {
                    "month": month_str,
                    "month_name": month_name_str,
                    "count": data["inward_count"] or 0,
                    "quantity": data["inward_quantity"] or 0,
                }
            )

            monthly_outward.append(
                {
                    "month": month_str,
                    "month_name": month_name_str,
                    "count": data["outward_count"] or 0,
                    "quantity": data["outward_quantity"] or 0,
                }
            )

        # 2. Low stock items
        low_stock_parts = (
            Part.objects.filter(
                total_stock__lt=F("critical_low_threshold"),
                active=True,
                critical_low_threshold__gt=0,
            )
            .select_related("category")
            .values(
                "id",
                "name",
                "description",
                "IPN",
                "total_stock",
                "critical_low_threshold",
                "category__name",
                "datasheet_link",
            )
        )

        low_stock_items = []
        for part in low_stock_parts:
            low_stock_items.append(
                {
                    "part_id": part["id"],
                    "part_name": part["name"],
                    "part_description": part["description"],
                    "part_ipn": part["IPN"],
                    "current_stock": part["total_stock"],
                    "critical_threshold": part["critical_low_threshold"],
                    "stock_deficit": part["critical_low_threshold"]
                    - part["total_stock"],
                    "category_name": part["category__name"],
                    "datasheet_link": part["datasheet_link"],
                }
            )

        # 3. Old stock items (no movement in 90+ days)
        three_months_ago = timezone.now() - timedelta(days=90)

        old_stock_parts = (
            Part.objects.filter(active=True, total_stock__gt=0)
            .filter(
                Q(last_outward_date__lt=three_months_ago)
                | Q(
                    last_outward_date__isnull=True,
                    creation_date__lt=three_months_ago.date(),
                )
            )
            .select_related("category")
            .values(
                "id",
                "name",
                "description",
                "IPN",
                "total_stock",
                "last_outward_date",
                "creation_date",
                "category__name",
                "datasheet_link",
            )
        )

        old_stock_items = []
        for part in old_stock_parts:
            if part["last_outward_date"]:
                days_since_movement = (timezone.now() - part["last_outward_date"]).days
                last_movement = part["last_outward_date"]
            else:
                days_since_movement = (
                    timezone.now().date() - part["creation_date"]
                ).days
                last_movement = None

            if days_since_movement >= 90:
                old_stock_items.append(
                    {
                        "part_id": part["id"],
                        "part_name": part["name"],
                        "part_description": part["description"],
                        "part_ipn": part["IPN"],
                        "current_stock": part["total_stock"],
                        "last_outward_date": last_movement,
                        "days_since_movement": days_since_movement,
                        "category_name": part["category__name"],
                        "datasheet_link": part["datasheet_link"],
                    }
                )

        # 4. Summary statistics
        total_parts = Part.objects.filter(active=True).count()
        total_transactions = StockTransaction.objects.count()
        recent_transactions = StockTransaction.objects.filter(
            transaction_date__gte=timezone.now() - timedelta(days=30)
        ).count()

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

        serializer = DashboardMetricsSerializer(metrics)
        return Response(serializer.data)

    except Exception as e:
        return Response(
            {"error": f"Failed to generate dashboard metrics: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def unread_notification_count(request):
    """Get count of unread notifications for the current user."""
    queryset = NotificationAlert.objects.filter(is_read=False)

    if not request.user.is_superuser:
        queryset = queryset.filter(Q(user=request.user) | Q(user=None))

    count = queryset.count()

    return Response({"unread_count": count, "timestamp": timezone.now()})


@api_view(["GET"])
@permission_classes([ViewOnlyPermission])
def recent_notifications(request):
    """Get recent notifications for the current user."""
    # Get limit from query params (default 10)
    limit = int(request.GET.get("limit", 10))

    queryset = NotificationAlert.objects.filter(
        created_date__gte=timezone.now() - timedelta(days=7)
    )

    if not request.user.is_superuser:
        queryset = queryset.filter(Q(user=request.user) | Q(user=None))

    notifications = queryset.select_related("part", "user", "part__category").order_by(
        "-created_date"
    )[:limit]

    serializer = NotificationAlertBriefSerializer(notifications, many=True)

    return Response(
        {
            "notifications": serializer.data,
            "count": len(serializer.data),
            "timestamp": timezone.now(),
        }
    )


@api_view(["POST"])
@permission_classes([NotificationPermission])
def dismiss_notification(request, pk):
    """Dismiss (delete) a specific notification."""
    try:
        queryset = NotificationAlert.objects.all()

        if not request.user.is_superuser:
            queryset = queryset.filter(Q(user=request.user) | Q(user=None))

        notification = queryset.get(pk=pk)
        notification.delete()

        return Response(
            {"success": True, "message": "Notification dismissed successfully"}
        )

    except NotificationAlert.DoesNotExist:
        return Response(
            {"error": "Notification not found or access denied"},
            status=status.HTTP_404_NOT_FOUND,
        )
    except Exception as e:
        return Response(
            {"error": f"Failed to dismiss notification: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
