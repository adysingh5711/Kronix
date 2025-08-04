"""Task definitions for the 'importer' app."""

from datetime import timedelta

import structlog

import Kronix.helpers
import Kronix.tasks

logger = structlog.get_logger("kronix")


def import_data(session_id: int):
    """Load data from the provided file.

    Attempt to load data from the provided file, and potentially handle any errors.
    """
    import importer.models
    import importer.operations
    import importer.status_codes

    try:
        session = importer.models.DataImportSession.objects.get(pk=session_id)
        logger.info("Loading data from session ID '%s'", session_id)
        session.import_data()
    except (ValueError, importer.models.DataImportSession.DoesNotExist):
        logger.error("Data import session with ID '%s' does not exist", session_id)
        return


@Kronix.tasks.scheduled_task(Kronix.tasks.ScheduledTask.DAILY)
def cleanup_import_sessions():
    """Periodically remove old import sessions.

    Every 5 days, remove any importer sessions that are more than 5 days old
    """
    CLEANUP_DAYS = 5

    import importer.models

    if not Kronix.tasks.check_daily_holdoff("cleanup_import_sessions", CLEANUP_DAYS):
        return

    logger.info("Cleaning old data import sessions")

    before = Kronix.helpers.current_date() - timedelta(days=CLEANUP_DAYS)

    sessions = importer.models.DataImportSession.objects.filter(timestamp__lte=before)

    if sessions.count() > 0:
        logger.info("Deleting %s old data import sessions", sessions.count())
        sessions.delete()

    Kronix.tasks.record_task_success("cleanup_import_sessions")
