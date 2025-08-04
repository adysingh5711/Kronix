#!/bin/bash
#
# packager.io preinstall/preremove script
#
echo "# PRI01| Running preinstall script - start - $(date)"
PATH=${APP_HOME}/env/bin:${APP_HOME}/:/sbin:/bin:/usr/sbin:/usr/bin:

# Envs that should be passed to setup commands
export SETUP_ENVS=PATH,APP_HOME,KRONIX_MEDIA_ROOT,KRONIX_STATIC_ROOT,KRONIX_BACKUP_DIR,KRONIX_PLUGINS_ENABLED,KRONIX_PLUGIN_FILE,KRONIX_CONFIG_FILE,KRONIX_SECRET_KEY_FILE,KRONIX_DB_ENGINE,KRONIX_DB_NAME,KRONIX_DB_USER,KRONIX_DB_PASSWORD,KRONIX_DB_HOST,KRONIX_DB_PORT,KRONIX_ADMIN_USER,KRONIX_ADMIN_EMAIL,KRONIX_ADMIN_PASSWORD,SETUP_NGINX_FILE,SETUP_ADMIN_PASSWORD_FILE,SETUP_NO_CALLS,SETUP_DEBUG,SETUP_EXTRA_PIP,SETUP_PYTHON

if test -f "${APP_HOME}/env/bin/pip"; then
  # Check if clear-generated is available
  if sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && invoke int.clear-generated --help" > /dev/null 2>&1; then
    echo "# PRI02| Clearing precompiled files"
    sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && invoke int.clear-generated"
  else
    echo "# PRI02| Clearing precompiled files - skipping"
  fi
else
  echo "# PRI02| No python environment found - skipping"
fi

echo "# PRI03| Running preinstall script - done - $(date)"
