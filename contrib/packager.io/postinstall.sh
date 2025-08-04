#!/bin/bash
#
# packager.io postinstall script
#

echo "# POI01| Running postinstall script - start - $(date)"
exec > >(tee ${APP_HOME}/log/setup_$(date +"%F_%H_%M_%S").log) 2>&1

PATH=${APP_HOME}/env/bin:${APP_HOME}/:/sbin:/bin:/usr/sbin:/usr/bin:

# import functions
echo "# POI01| Importing functions"
. ${APP_HOME}/contrib/packager.io/functions.sh
echo "# POI01| Functions imported"

# Envs that should be passed to setup commands
export SETUP_ENVS=PATH,APP_HOME,KRONIX_MEDIA_ROOT,KRONIX_STATIC_ROOT,KRONIX_BACKUP_DIR,KRONIX_SITE_URL,KRONIX_PLUGINS_ENABLED,KRONIX_PLUGIN_FILE,KRONIX_CONFIG_FILE,KRONIX_SECRET_KEY_FILE,KRONIX_DB_ENGINE,KRONIX_DB_NAME,KRONIX_DB_USER,KRONIX_DB_PASSWORD,KRONIX_DB_HOST,KRONIX_DB_PORT,KRONIX_ADMIN_USER,KRONIX_ADMIN_EMAIL,KRONIX_ADMIN_PASSWORD,SETUP_NGINX_FILE,SETUP_ADMIN_PASSWORD_FILE,SETUP_NO_CALLS,SETUP_DEBUG,SETUP_EXTRA_PIP,SETUP_PYTHON,SETUP_ADMIN_NOCREATION

# Get the envs
detect_local_env

# default config
export CONF_DIR=/etc/kronix
export DATA_DIR=${APP_HOME}/data
# Setup variables
export SETUP_NGINX_FILE=${SETUP_NGINX_FILE:-/etc/nginx/sites-enabled/kronix.conf}
export SETUP_ADMIN_PASSWORD_FILE=${CONF_DIR}/admin_password.txt
export SETUP_NO_CALLS=${SETUP_NO_CALLS:-false}
export SETUP_PYTHON=${SETUP_PYTHON:-python3.9}
export SETUP_ADMIN_NOCREATION=${SETUP_ADMIN_NOCREATION:-false}
# SETUP_DEBUG can be set to get debug info
# SETUP_EXTRA_PIP can be set to install extra pip packages
# SETUP_PYTHON can be set to use a different python version

# get base info
detect_envs
detect_docker
detect_initcmd
detect_ip
detect_python

# Check if we are updating and need to alert
echo "# POI08| Checking if update checks are needed"
if [ -z "$2" ]; then
  echo "# POI08| Normal install - no need for checks"
else
  update_checks $2
fi

# create processes
create_initscripts
create_admin

# run updates
stop_kronix
update_or_install
# Write config file
if [ "${SETUP_CONF_LOADED}" = "true" ]; then
  set_env
fi
set_site
start_kronix

# show info
final_message
echo "# POI17| Running postinstall script - done - $(date)"
