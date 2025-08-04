"""Version information for Kronix.

Provides information on the current Kronix version
"""

import logging
import os
import pathlib
import platform
import re
import sys
from datetime import datetime as dt
from datetime import timedelta as td

import django
from django.conf import settings

from .api_version import KRONIX_API_TEXT, KRONIX_API_VERSION

# Kronix software version
KRONIX_SW_VERSION = "0.18.0 dev"


logger = logging.getLogger("kronix")


# Discover git
try:
    from dulwich.errors import NotGitRepository
    from dulwich.porcelain import active_branch
    from dulwich.repo import Repo

    try:
        main_repo = Repo(pathlib.Path(__file__).parent.parent.parent.parent.parent)
        main_commit = main_repo[main_repo.head()]
    except NotGitRepository:
        # If we are running in a docker container, the repo may not be available
        logger.warning("KRONIX-W3: Could not detect git information.")
        main_repo = None
        main_commit = None

    try:
        main_branch = active_branch(main_repo) if main_repo else None
    except (KeyError, IndexError):
        logger.warning("KRONIX-W1: Current branch could not be detected.")
        main_branch = None
except ImportError:
    logger.warning(
        "KRONIX-W2: Dulwich module not found, git information will not be available."
    )
    main_repo = None
    main_commit = None
    main_branch = None
except Exception as exc:
    logger.warning("KRONIX-W3: Could not detect git information.", exc_info=exc)
    main_repo = None
    main_commit = None
    main_branch = None


def checkMinPythonVersion():
    """Check that the Python version is at least 3.9."""
    version = sys.version.split(" ")[0]
    docs = "https://docs.kronix.org/en/stable/start/intro/#python-requirements"

    msg = f"""
    Kronix requires Python 3.9 or above - you are running version {version}.
    - Refer to the Kronix documentation for more information:
    - {docs}
    """

    if sys.version_info.major < 3:
        raise RuntimeError(msg)

    if sys.version_info.major == 3 and sys.version_info.minor < 9:
        raise RuntimeError(msg)

    print(f"Python version {version} - {sys.executable}")


def kronixInstanceName():
    """Returns the InstanceName settings for the current database."""
    from common.settings import get_global_setting

    return get_global_setting("KRONIX_INSTANCE")


def kronixInstanceTitle():
    """Returns the InstanceTitle for the current database."""
    from common.settings import get_global_setting

    if get_global_setting("KRONIX_INSTANCE_TITLE"):
        return get_global_setting("KRONIX_INSTANCE")

    return "Kronix"


def kronixVersion():
    """Returns the Kronix version string."""
    return KRONIX_SW_VERSION.lower().strip()


def kronixVersionTuple(version=None):
    """Return the Kronix version string as (maj, min, sub) tuple."""
    if version is None:
        version = KRONIX_SW_VERSION

    match = re.match(r"^.*(\d+)\.(\d+)\.(\d+).*$", str(version))

    return [int(g) for g in match.groups()]


def isKronixDevelopmentVersion():
    """Return True if current Kronix version is a "development" version."""
    return kronixVersion().endswith("dev")


def kronixDocsVersion():
    """Return the version string matching the latest documentation.

    Development -> "latest"
    Release -> "major.minor.sub" e.g. "0.5.2"
    """
    if isKronixDevelopmentVersion():
        return "latest"
    return KRONIX_SW_VERSION  # pragma: no cover


def kronixDocUrl():
    """Return URL for Kronix documentation site."""
    tag = kronixDocsVersion()
    return f"https://docs.kronix.org/en/{tag}"


def kronixAppUrl():
    """Return URL for Kronix app site."""
    return "https://docs.kronix.org/app/"


def kronixGithubUrl():
    """Return URL for Kronix github site."""
    return "https://github.com/Kronix/kronix/"


def isKronixUpToDate():
    """Test if the Kronix instance is "up to date" with the latest version.

    A background task periodically queries GitHub for latest version, and stores it to the database as "_KRONIX_LATEST_VERSION"
    """
    from common.settings import get_global_setting

    latest = get_global_setting(
        "_KRONIX_LATEST_VERSION", backup_value=None, create=False
    )

    # No record for "latest" version - we must assume we are up to date!
    if not latest:
        return True

    # Extract "tuple" version (Python can directly compare version tuples)
    latest_version = kronixVersionTuple(latest)  # pragma: no cover
    KRONIX_version = kronixVersionTuple()  # pragma: no cover

    return KRONIX_version >= latest_version  # pragma: no cover


def kronixApiVersion():
    """Returns current API version of Kronix."""
    return KRONIX_API_VERSION


def parse_version_text():
    """Parse the version text to structured data."""
    patched_data = KRONIX_API_TEXT.split("\n\n")
    # Remove first newline on latest version
    patched_data[0] = patched_data[0].replace("\n", "", 1)

    latest_version = f"v{KRONIX_API_VERSION}"
    version_data = {}
    for version in patched_data:
        data = version.split("\n")

        version_split = data[0].split(" -> ")
        version_string = version_split[0].strip()
        if version_string == "":
            continue

        version_detail = (
            version_split[1].split(":", 1) if len(version_split) > 1 else [""]
        )
        new_data = {
            "version": version_string,
            "date": version_detail[0].strip(),
            "gh": version_detail[1].strip() if len(version_detail) > 1 else None,
            "text": data[1:],
            "latest": latest_version == version_string,
        }
        version_data[version_string] = new_data
    return version_data


KRONIX_API_TEXT_DATA = parse_version_text()
"""Pre-processed API version text."""


def kronixApiText(versions: int = 10, start_version: int = 0):
    """Returns API version descriptors.

    Args:
        versions: Number of versions to return. Default: 10
        start_version: first version to report. Defaults to return the latest {versions} versions.
    """
    version_data = KRONIX_API_TEXT_DATA

    # Define the range of versions to return
    if start_version == 0:
        start_version = KRONIX_API_VERSION - versions + 1

    return {
        f"v{a}": version_data.get(f"v{a}", None)
        for a in range(start_version, start_version + versions)
    }


def kronixDjangoVersion():
    """Returns the version of Django library."""
    return django.get_version()


def kronixPythonVersion():
    """Returns the version of python."""
    return sys.version.split(" ")[0]


def kronixCommitHash():
    """Returns the git commit hash for the running codebase."""
    # First look in the environment variables, i.e. if running in docker
    commit_hash = os.environ.get("KRONIX_COMMIT_HASH", "")

    if commit_hash:
        return commit_hash

    if main_commit is None:
        return None
    return main_commit.sha().hexdigest()[0:7]


def kronixCommitDate():
    """Returns the git commit date for the running codebase."""
    # First look in the environment variables, e.g. if running in docker
    commit_date = os.environ.get("KRONIX_COMMIT_DATE", "")

    if commit_date:
        return commit_date.split(" ")[0]

    if main_commit is None:
        return None

    commit_dt = dt.fromtimestamp(main_commit.commit_time) + td(
        seconds=main_commit.commit_timezone
    )
    return str(commit_dt.date())


def kronixBranch():
    """Returns the branch for the running codebase - if set."""
    # First look in the environment variables, e.g. if running in docker

    branch = os.environ.get("KRONIX_PKG_BRANCH", "")

    if branch:
        return branch

    if main_branch is None:
        return None
    return main_branch.decode("utf-8")


def kronixTarget():
    """Returns the target platform for the running codebase - if set."""
    # First look in the environment variables, e.g. if running in docker

    return os.environ.get("KRONIX_PKG_TARGET", None)


def kronixPlatform():
    """Returns the platform for the instance."""
    return platform.platform(aliased=True)


def kronixDatabase():
    """Return the Kronix database backend e.g. 'postgresql'."""
    return settings.DB_ENGINE


def KRONIX_identifier(override_announce: bool = False):
    """Return the Kronix instance ID."""
    from common.settings import get_global_setting

    if override_announce or get_global_setting(
        "KRONIX_ANNOUNCE_ID", enviroment_key="KRONIX_ANNOUNCE_ID"
    ):
        return get_global_setting("KRONIX_INSTANCE_ID", default="")
    return None
