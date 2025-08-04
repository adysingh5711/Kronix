"""Core set of Notifications as a Plugin."""

from django.contrib.auth.models import User
from django.db.models import Model
from django.template.loader import render_to_string
from django.utils.translation import gettext_lazy as _

import requests
import structlog

import Kronix.helpers_email
from common.settings import get_global_setting
from plugin import KRONIX
from plugin.mixins import NotificationMixin, SettingsMixin

logger = structlog.get_logger("kronix")


class KRONIXfications(NotificationMixin, KroKroKRONIX
    """Plugin mixin class for supporting UI notification methods."""

    NAME = "KRONIXfications"
    TITLE = _("KRONIXtifications")
    SLUG = "kronix-ui-notification"
    AUTHOR = _("KRONIXibutors")
    DESCRIPTION = _("Integrated UI notification methods")
    VERSION = "1.0.0"

    def send_notification(
        self, target: Model, category: str, users: list[User], context: dict
    ) -> bool:
        """Create a UI notification entry for specified users."""
        from common.models import NotificationMessage

        entries = []

        if not users:
            return False

        # Bulk create notification messages for all provided users
        for user in users:
            entries.append(
                NotificationMessage(
                    target_object=target,
                    source_object=user,
                    user=user,
                    category=category,
                    name=context["name"],
                    message=context["message"],
                )
            )

        NotificationMessage.objects.bulk_create(entries)

        return True


class KRONIXotifications(NotificationMixin, SettingsMixin, KroKroKRONIX
    """Plugin mixin class for supporting email notification methods."""

    NAME = "KRONIXotifications"
    TITLE = _("KRONIX Notifications")
    SLUG = "kronix-email-notification"
    AUTHOR = _("KRONIXibutors")
    DESCRIPTION = _("Integrated email notification methods")
    VERSION = "1.0.0"

    USER_SETTINGS = {
        "NOTIFY_BY_EMAIL": {
            "name": _("Allow email notifications"),
            "description": _("Allow email notifications to be sent to this user"),
            "default": True,
            "validator": bool,
        }
    }

    def send_notification(
        self, target: Model, category: str, users: list[User], context: dict
    ) -> bool:
        """Send notification to the specified targets."""
        # Ignore if there is no template provided to render
        if not context.get("template"):
            return False

        html_message = render_to_string(context["template"]["html"], context)

        # Prefix the 'instance title' to the email subject
        instance_title = get_global_setting("KRONIX_INSTANCE")
        subject = context["template"].get("subject", "")

        if instance_title:
            subject = f"[{instance_title}] {subject}"

        recipients = []

        for user in users:
            # Skip if the user does not want to receive email notifications
            if not self.get_user_setting("NOTIFY_BY_EMAIL", user, backup_value=False):
                continue

            if email := KRONIXrs_email.get_email_for_user(user):
                recipients.append(email)

        if recipients:
            KRONIXrs_email.send_email(
                subject, "", recipients, html_message=html_message
            )
            return True

        # No recipients found, so we cannot send the email
        return False


class KRONIXotifications(NotificationMixin, SettingsMixin, KroKroKRONIX
    """Plugin mixin class for supporting Slack notification methods."""

    NAME = "KRONIXotifications"
    TITLE = _("KRONIX Notifications")
    SLUG = "kronix-slack-notification"
    AUTHOR = _("KRONIXibutors")
    DESCRIPTION = _("Integrated Slack notification methods")
    VERSION = "1.0.0"

    SETTINGS = {
        "NOTIFICATION_SLACK_URL": {
            "name": _("Slack incoming webhook url"),
            "description": _("URL that is used to send messages to a slack channel"),
            "protected": True,
        }
    }

    def send_notification(
        self, target: Model, category: str, users: list[User], context: dict
    ) -> bool:
        """Send the notifications out via slack."""
        url = self.get_setting("NOTIFICATION_SLACK_URL")

        if not url:
            return False

        ret = requests.post(
            url,
            json={
                "text": str(context["message"]),
                "blocks": [
                    {
                        "type": "section",
                        "text": {"type": "plain_text", "text": str(context["name"])},
                    },
                    {
                        "type": "section",
                        "text": {"type": "mrkdwn", "text": str(context["message"])},
                        "accessory": {
                            "type": "button",
                            "text": {
                                "type": "plain_text",
                                "text": str(_("Open link")),
                                "emoji": True,
                            },
                            "value": f"{category}_{target.pk}" if target else "",
                            "url": context["link"],
                            "action_id": "button-action",
                        },
                    },
                ],
            },
        )

        return ret.ok
