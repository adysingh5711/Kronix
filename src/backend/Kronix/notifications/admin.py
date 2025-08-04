"""Admin interface for Kronix LIMS Notifications."""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import NotificationAlert


@admin.register(NotificationAlert)
class NotificationAlertAdmin(admin.ModelAdmin):
    """Admin class for NotificationAlert model."""

    list_display = (
        "alert_type",
        "part_link",
        "severity",
        "is_read",
        "created_date",
        "user_link",
        "message_preview",
    )

    list_filter = (
        "alert_type",
        "severity",
        "is_read",
        "created_date",
        "part__category",
    )

    search_fields = (
        "message",
        "part__name",
        "part__description",
        "part__IPN",
        "user__username",
        "user__email",
    )

    readonly_fields = ("created_date", "age_display")

    date_hierarchy = "created_date"

    # Organize fields for better usability
    fieldsets = (
        (
            "Alert Information",
            {
                "fields": (
                    "alert_type",
                    "severity",
                    "message",
                    "created_date",
                    "age_display",
                )
            },
        ),
        ("Related Objects", {"fields": ("part", "user")}),
        (
            "Status",
            {"fields": ("is_read",), "description": "Alert acknowledgment status"},
        ),
    )

    autocomplete_fields = ["part", "user"]

    actions = ["mark_as_read", "mark_as_unread", "delete_selected"]

    def get_queryset(self, request):
        """Optimize queryset with select_related for better performance."""
        return (
            super()
            .get_queryset(request)
            .select_related("part", "user", "part__category")
        )

    def part_link(self, obj):
        """Display part as a clickable link."""
        if obj.part:
            url = reverse("admin:part_part_change", args=[obj.part.pk])
            return format_html('<a href="{}">{}</a>', url, obj.part.name)
        return "-"

    part_link.short_description = "Part"
    part_link.admin_order_field = "part__name"

    def user_link(self, obj):
        """Display user as a clickable link."""
        if obj.user:
            url = reverse("admin:auth_user_change", args=[obj.user.pk])
            return format_html('<a href="{}">{}</a>', url, obj.user.username)
        return "All Users"

    user_link.short_description = "User"
    user_link.admin_order_field = "user__username"

    def message_preview(self, obj):
        """Display a truncated version of the message."""
        if len(obj.message) > 100:
            return obj.message[:100] + "..."
        return obj.message

    message_preview.short_description = "Message Preview"

    def age_display(self, obj):
        """Display the age of the alert in a human-readable format."""
        age_days = obj.age_in_days
        if age_days == 0:
            return "Today"
        elif age_days == 1:
            return "1 day ago"
        else:
            return f"{age_days} days ago"

    age_display.short_description = "Age"

    def mark_as_read(self, request, queryset):
        """Mark selected alerts as read."""
        updated = queryset.update(is_read=True)
        self.message_user(request, f"{updated} alert(s) marked as read.")

    mark_as_read.short_description = "Mark selected alerts as read"

    def mark_as_unread(self, request, queryset):
        """Mark selected alerts as unread."""
        updated = queryset.update(is_read=False)
        self.message_user(request, f"{updated} alert(s) marked as unread.")

    mark_as_unread.short_description = "Mark selected alerts as unread"

    def has_delete_permission(self, request, obj=None):
        """Allow deletion of notifications."""
        return request.user.is_superuser or request.user.has_perm(
            "notifications.delete_notificationalert"
        )

    def get_readonly_fields(self, request, obj=None):
        """Make created_date readonly for existing objects."""
        readonly_fields = list(self.readonly_fields)
        if obj:  # Editing an existing object
            readonly_fields.extend(["alert_type", "part"])
        return readonly_fields
