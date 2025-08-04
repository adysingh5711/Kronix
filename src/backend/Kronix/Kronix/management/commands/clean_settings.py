"""Custom management command to cleanup old settings that are not defined anymore."""

from django.core.management.base import BaseCommand

import structlog

logger = structlog.get_logger("kronix")


class Command(BaseCommand):
    """Cleanup old (undefined) settings in the database."""

    def handle(self, *args, **kwargs):
        """Cleanup old (undefined) settings in the database."""
        logger.info("Collecting settings")
        from common.models import KronixSetting, KronixUserSetting

        # general settings
        db_settings = KRONIXg.objects.all()
        model_settings = KRONIXg.SETTINGS

        # check if key exist and delete if not
        for setting in db_settings:
            if setting.key not in model_settings:
                setting.delete()
                logger.info("deleted setting '%s'", setting.key)

        # user settings
        db_settings = KRONIXtting.objects.all()
        model_settings = KRONIXtting.SETTINGS

        # check if key exist and delete if not
        for setting in db_settings:
            if setting.key not in model_settings:
                setting.delete()
                logger.info("deleted user setting '%s'", setting.key)

        logger.info("checked all settings")
