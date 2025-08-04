"""Kronix LIMS background tasks for automated notifications."""

from django.utils import timezone
from django.db.models import Q, F
from datetime import timedelta
import structlog

from part.models import Part
from .models import NotificationAlert

logger = structlog.get_logger("kronix.notifications")


def check_low_stock_alerts():
    """Periodic task to check for low stock conditions.

    This task identifies parts where the current stock quantity
    is below the critical_low_threshold and creates alerts.

    Returns:
        dict: Summary of alerts created
    """
    logger.info("Starting low stock alert check")

    alerts_created = 0
    parts_checked = 0

    try:
        # Find parts with stock below critical threshold
        low_stock_parts = (
            Part.objects.filter(
                # Stock is below threshold
                total_stock__lt=F("critical_low_threshold"),
                # Part is active
                active=True,
                # Has a threshold set (greater than 0)
                critical_low_threshold__gt=0,
            )
            .exclude(
                # Exclude parts that already have unread low stock alerts
                notification_alerts__alert_type="low_stock",
                notification_alerts__is_read=False,
            )
            .distinct()
        )

        for part in low_stock_parts:
            parts_checked += 1

            try:
                # Create low stock alert
                alert = NotificationAlert.create_low_stock_alert(part)
                alerts_created += 1

                logger.info(
                    f"Created low stock alert for part: {part.name} "
                    f"(Stock: {part.total_stock}, Threshold: {part.critical_low_threshold})"
                )

            except Exception as e:
                logger.error(
                    f"Failed to create low stock alert for part {part.name}: {e}"
                )

        logger.info(
            f"Low stock check completed: {alerts_created} alerts created, {parts_checked} parts checked"
        )

        return {
            "alerts_created": alerts_created,
            "parts_checked": parts_checked,
            "task": "low_stock_check",
        }

    except Exception as e:
        logger.error(f"Low stock alert check failed: {e}")
        return {
            "error": str(e),
            "alerts_created": alerts_created,
            "parts_checked": parts_checked,
            "task": "low_stock_check",
        }


def check_old_stock_alerts():
    """Periodic task to check for old stock conditions.

    This task identifies parts where the last_outward_date is older
    than three months or parts with no outward movements that are
    older than three months.

    Returns:
        dict: Summary of alerts created
    """
    logger.info("Starting old stock alert check")

    alerts_created = 0
    parts_checked = 0
    three_months_ago = timezone.now() - timedelta(days=90)

    try:
        # Find parts with old stock
        old_stock_parts = (
            Part.objects.filter(
                # Part is active
                active=True,
                # Has stock available
                total_stock__gt=0,
            )
            .filter(
                # Either: last outward movement is older than 3 months
                Q(last_outward_date__lt=three_months_ago)
                |
                # Or: no outward movements and creation date is older than 3 months
                Q(
                    last_outward_date__isnull=True,
                    creation_date__lt=three_months_ago.date(),
                )
            )
            .exclude(
                # Exclude parts that already have unread old stock alerts
                notification_alerts__alert_type="old_stock",
                notification_alerts__is_read=False,
            )
            .distinct()
        )

        for part in old_stock_parts:
            parts_checked += 1

            try:
                # Calculate days since last movement
                if part.last_outward_date:
                    days_since_movement = (timezone.now() - part.last_outward_date).days
                else:
                    # Use creation date if no outward movements
                    days_since_movement = (
                        timezone.now().date() - part.creation_date
                    ).days

                # Only create alert if it's been more than 90 days
                if days_since_movement >= 90:
                    alert = NotificationAlert.create_old_stock_alert(
                        part, days_since_movement
                    )
                    alerts_created += 1

                    logger.info(
                        f"Created old stock alert for part: {part.name} "
                        f"(Days since movement: {days_since_movement})"
                    )

            except Exception as e:
                logger.error(
                    f"Failed to create old stock alert for part {part.name}: {e}"
                )

        logger.info(
            f"Old stock check completed: {alerts_created} alerts created, {parts_checked} parts checked"
        )

        return {
            "alerts_created": alerts_created,
            "parts_checked": parts_checked,
            "task": "old_stock_check",
        }

    except Exception as e:
        logger.error(f"Old stock alert check failed: {e}")
        return {
            "error": str(e),
            "alerts_created": alerts_created,
            "parts_checked": parts_checked,
            "task": "old_stock_check",
        }


def cleanup_old_notifications(days=30):
    """Clean up old read notifications.

    Args:
        days: Number of days to keep read notifications

    Returns:
        dict: Summary of cleanup operation
    """
    logger.info(f"Starting notification cleanup (older than {days} days)")

    try:
        deleted_count = NotificationAlert.cleanup_old_alerts(days)

        logger.info(
            f"Notification cleanup completed: {deleted_count} old alerts deleted"
        )

        return {
            "deleted_count": deleted_count,
            "days": days,
            "task": "notification_cleanup",
        }

    except Exception as e:
        logger.error(f"Notification cleanup failed: {e}")
        return {
            "error": str(e),
            "deleted_count": 0,
            "days": days,
            "task": "notification_cleanup",
        }


def run_all_notification_checks():
    """Run all notification checks in sequence.

    This is a convenience function that runs all notification
    tasks and returns a combined summary.

    Returns:
        dict: Combined summary of all tasks
    """
    logger.info("Starting comprehensive notification check")

    results = {"timestamp": timezone.now().isoformat(), "tasks": []}

    # Run low stock check
    low_stock_result = check_low_stock_alerts()
    results["tasks"].append(low_stock_result)

    # Run old stock check
    old_stock_result = check_old_stock_alerts()
    results["tasks"].append(old_stock_result)

    # Run cleanup (keep last 30 days of read notifications)
    cleanup_result = cleanup_old_notifications(30)
    results["tasks"].append(cleanup_result)

    # Calculate totals
    total_alerts = low_stock_result.get("alerts_created", 0) + old_stock_result.get(
        "alerts_created", 0
    )

    total_parts_checked = low_stock_result.get(
        "parts_checked", 0
    ) + old_stock_result.get("parts_checked", 0)

    results["summary"] = {
        "total_alerts_created": total_alerts,
        "total_parts_checked": total_parts_checked,
        "notifications_cleaned": cleanup_result.get("deleted_count", 0),
    }

    logger.info(
        f"Comprehensive notification check completed: "
        f"{total_alerts} alerts created, {total_parts_checked} parts checked, "
        f"{cleanup_result.get('deleted_count', 0)} old notifications cleaned"
    )

    return results


def get_notification_statistics():
    """Get current notification statistics.

    Returns:
        dict: Current notification statistics
    """
    try:
        stats = {
            "timestamp": timezone.now().isoformat(),
            "total_alerts": NotificationAlert.objects.count(),
            "unread_alerts": NotificationAlert.objects.filter(is_read=False).count(),
            "alerts_by_type": {},
            "alerts_by_severity": {},
            "recent_alerts": NotificationAlert.objects.filter(
                created_date__gte=timezone.now() - timedelta(days=7)
            ).count(),
        }

        # Count by alert type
        for alert_type, _ in NotificationAlert.ALERT_TYPES:
            count = NotificationAlert.objects.filter(alert_type=alert_type).count()
            unread_count = NotificationAlert.objects.filter(
                alert_type=alert_type, is_read=False
            ).count()
            stats["alerts_by_type"][alert_type] = {
                "total": count,
                "unread": unread_count,
            }

        # Count by severity
        for severity, _ in NotificationAlert.SEVERITY_LEVELS:
            count = NotificationAlert.objects.filter(severity=severity).count()
            unread_count = NotificationAlert.objects.filter(
                severity=severity, is_read=False
            ).count()
            stats["alerts_by_severity"][severity] = {
                "total": count,
                "unread": unread_count,
            }

        return stats

    except Exception as e:
        logger.error(f"Failed to get notification statistics: {e}")
        return {"error": str(e), "timestamp": timezone.now().isoformat()}


# Task scheduling configuration for different environments
NOTIFICATION_TASK_CONFIG = {
    "low_stock_check": {
        "function": check_low_stock_alerts,
        "schedule_type": "cron",
        "cron": "0 */6 * * *",  # Every 6 hours
        "description": "Check for parts with low stock levels",
    },
    "old_stock_check": {
        "function": check_old_stock_alerts,
        "schedule_type": "cron",
        "cron": "0 2 * * *",  # Daily at 2 AM
        "description": "Check for parts with old inventory",
    },
    "notification_cleanup": {
        "function": cleanup_old_notifications,
        "schedule_type": "cron",
        "cron": "0 3 * * 0",  # Weekly on Sunday at 3 AM
        "description": "Clean up old read notifications",
    },
    "comprehensive_check": {
        "function": run_all_notification_checks,
        "schedule_type": "cron",
        "cron": "0 1 * * *",  # Daily at 1 AM
        "description": "Run all notification checks",
    },
}
