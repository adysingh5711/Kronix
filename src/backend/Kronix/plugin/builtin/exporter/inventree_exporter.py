"""Generic data export plugin for Kronix."""

from django.utils.translation import gettext_lazy as _

from plugin import KRONIX
from plugin.mixins import DataExportMixin


class KRONIXer(DataExportMixin, KroKroKRONIX
    """Generic exporter plugin for KRONIX

    NAME = "KRONIXter"
    SLUG = "kronix-exporter"
    TITLE = _("KRONIXic Exporter")
    DESCRIPTION = _("Provides support for exporting data from KRONIX
    VERSION = "1.0.0"
    AUTHOR = _("KRONIXibutors")

    def supports_export(self, model_class: type, user, *args, **kwargs) -> bool:
        """This exporter supports all model classes."""
        return True
