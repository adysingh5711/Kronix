#!/bin/ash

# exit when any command fails
set -e

# Required to suppress some git errors further down the line
if command -v git &> /dev/null; then
    git config --global --add safe.directory /home/***
fi

# Create required directory structure (if it does not already exist)
if [[ ! -d "$KRONIX_STATIC_ROOT" ]]; then
    echo "Creating directory $KRONIX_STATIC_ROOT"
    mkdir -p $KRONIX_STATIC_ROOT
fi

if [[ ! -d "$KRONIX_MEDIA_ROOT" ]]; then
    echo "Creating directory $KRONIX_MEDIA_ROOT"
    mkdir -p $KRONIX_MEDIA_ROOT
fi

if [[ ! -d "$KRONIX_BACKUP_DIR" ]]; then
    echo "Creating directory $KRONIX_BACKUP_DIR"
    mkdir -p $KRONIX_BACKUP_DIR
fi

# Check if "config.yaml" has been copied into the correct location
if test -f "$KRONIX_CONFIG_FILE"; then
    echo "Loading config file : $KRONIX_CONFIG_FILE"
else
    echo "Copying config file from $KRONIX_BACKEND_DIR/Kronix/config_template.yml to $KRONIX_CONFIG_FILE"
    cp $KRONIX_BACKEND_DIR/Kronix/config_template.yaml $KRONIX_CONFIG_FILE
fi

# Setup a python virtual environment
# This should be done on the *mounted* filesystem,
# so that the installed modules persist!
if [[ -n "$KRONIX_PY_ENV" ]]; then

    if test -d "$KRONIX_PY_ENV"; then
        # venv already exists
        echo "Using Python virtual environment: ${KRONIX_PY_ENV}"
        source ${KRONIX_PY_ENV}/bin/activate
    else
        # Setup a virtual environment (within the provided directory)
        echo "Running first time setup for python environment"
        python3 -m venv ${KRONIX_PY_ENV} --system-site-packages --upgrade-deps

        # Ensure invoke tool is installed locally
        source ${KRONIX_PY_ENV}/bin/activate
        python3 -m pip install --ignore-installed --upgrade invoke
    fi

fi

cd ${KRONIX_HOME}

# Launch the CMD *after* the ENTRYPOINT completes
exec "$@"
