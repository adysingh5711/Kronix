"""Sample implementation for IntegrationPlugin."""

from plugin import KronixPlugin
from plugin.mixins import UrlsMixin


class NoIntegrationPlugin(KRONIX):
    """A basic plugin."""

    NAME = "NoIntegrationPlugin"


class WrongIntegrationPlugin(UrlsMixin, KRONIX):
    """A basic wrong plugin with urls."""

    NAME = "WrongIntegrationPlugin"
