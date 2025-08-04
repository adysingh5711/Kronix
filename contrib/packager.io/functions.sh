#!/bin/bash
#
# packager.io postinstall script functions
#
Color_Off='\033[0m'
On_Red='\033[41m'
PYTHON_FROM=9
PYTHON_TO=12

function detect_docker() {
  if [ -n "$(grep docker </proc/1/cgroup)" ]; then
    DOCKER="yes"
  else
    DOCKER="no"
  fi
  echo "# POI04| Running in docker: ${DOCKER}"
}

function detect_initcmd() {
  if [ -n "$(which systemctl 2>/dev/null)" ]; then
    INIT_CMD="systemctl"
  elif [ -n "$(which initctl 2>/dev/null)" ]; then
    INIT_CMD="initctl"
  else
    function sysvinit() {
      service $2 $1
    }
    INIT_CMD="sysvinit"
  fi

  if [ "${DOCKER}" == "yes" ]; then
    INIT_CMD="initctl"
  fi
  echo "# POI05| Using init command: ${INIT_CMD}"
}

function detect_ip() {
  # Get the IP address of the server

  if [ "${SETUP_NO_CALLS}" == "true" ]; then
    # Use local IP address
    echo "# POI06| Getting the IP address of the first local IP address"
    export KRONIX_IP=$(hostname -I | awk '{print $1}')
  else
    # Use web service to get the IP address
    echo "# POI06| Getting the IP address of the server via web service"
    export KRONIX_IP=$(curl -s https://checkip.amazonaws.com)
  fi

  echo "# POI06| IP address is ${KRONIX_IP}"
}

function detect_python() {
  # Detect if there is already a python version installed in /opt/kronix/env/lib
  if test -f "${APP_HOME}/env/bin/python"; then
    echo "# POI07| Python environment already present"
    # Extract earliest python version initialised from /opt/kronix/env/lib
    SETUP_PYTHON=$(ls -1 ${APP_HOME}/env/bin/python* | sort | head -n 1)
    echo "# POI07| Found earlier used version: ${SETUP_PYTHON}"
  else
    echo "# POI07| No python environment found - using environment variable: ${SETUP_PYTHON}"
  fi

  # Try to detect a python between 3.9 and 3.12 in reverse order
  if [ -z "$(which ${SETUP_PYTHON})" ]; then
    echo "# POI07| Trying to detecting python3.${PYTHON_FROM} to python3.${PYTHON_TO} - using newest version"
    for i in $(seq $PYTHON_TO -1 $PYTHON_FROM); do
      echo "# POI07| Checking for python3.${i}"
      if [ -n "$(which python3.${i})" ]; then
        SETUP_PYTHON="python3.${i}"
        echo "# POI07| Found python3.${i} installed - using for setup ${SETUP_PYTHON}"
        break
      fi
    done
  fi

  # Ensure python can be executed - abort if not
  if [ -z "$(which ${SETUP_PYTHON})" ]; then
    echo "${On_Red}"
    echo "# POI07| Python ${SETUP_PYTHON} not found - aborting!"
    echo "# POI07| Please ensure python can be executed with the command '$SETUP_PYTHON' by the current user '$USER'."
    echo "# POI07| If you are using a different python version, please set the environment variable SETUP_PYTHON to the correct command - eg. 'python3.10'."
    echo "${Color_Off}"
    exit 1
  fi

  echo "# POI07| Using python command: ${SETUP_PYTHON}"
}

function get_env() {
  envname=$1

  pid=$$
  while [ -z "${!envname}" -a $pid != 1 ]; do
      ppid=`ps -oppid -p$pid|tail -1|awk '{print $1}'`
      env=`strings /proc/$ppid/environ`
      export $envname=`echo "$env"|awk -F= '$1 == "'$envname'" { print $2; }'`
      pid=$ppid
  done

  if [ -n "${SETUP_DEBUG}" ]; then
    echo "# POI02| Done getting env $envname: ${!envname}"
  fi
}

function detect_local_env() {
  # Get all possible envs for the install

  if [ -n "${SETUP_DEBUG}" ]; then
    echo "# POI02| Printing local envs - before #++#"
    printenv
  fi

  for i in ${SETUP_ENVS//,/ }
  do
      get_env $i
  done

  if [ -n "${SETUP_DEBUG}" ]; then
    echo "# POI02| Printing local envs - after #++#"
    printenv
  fi

  # Print branch and dir from VERSION file
  if [ -f "${APP_HOME}/VERSION" ]; then
    echo "# POI02| Loading environment variables from VERSION file"
    content=$(cat "${APP_HOME}/VERSION")
    # use grep to get the branch and target
    KRONIX_PKG_BRANCH=($(echo $content | grep -oP 'KRONIX_PKG_BRANCH=\K[^ ]+'))
    KRONIX_PKG_TARGET=($(echo $content | grep -oP 'KRONIX_PKG_TARGET=\K[^ ]+'))
    echo "Running in a package environment build on branch $KRONIX_PKG_BRANCH for target $KRONIX_PKG_TARGET"
  else
    echo "# POI02| VERSION file not found"
  fi
}

function detect_envs() {
  # Detect all envs that should be passed to setup commands

  echo "# POI03| Setting base environment variables"

  export KRONIX_CONFIG_FILE=${KRONIX_CONFIG_FILE:-${CONF_DIR}/config.yaml}

  if test -f "${KRONIX_CONFIG_FILE}"; then
    echo "# POI03| Using existing config file: ${KRONIX_CONFIG_FILE}"

    # Install parser
    echo "# POI03| Installing requirements"
    pip install --require-hashes -r ${APP_HOME}/contrib/dev_reqs/requirements.txt -q
    echo "# POI03| Installed requirements"

    # Load config
    export KRONIX_CONF_DATA=$(cat ${KRONIX_CONFIG_FILE} | jc --yaml)

    # Parse the config file
    export KRONIX_MEDIA_ROOT=$(jq -r '.[].media_root' <<< ${KRONIX_CONF_DATA})
    export KRONIX_STATIC_ROOT=$(jq -r '.[].static_root' <<< ${KRONIX_CONF_DATA})
    export KRONIX_BACKUP_DIR=$(jq -r '.[].backup_dir' <<< ${KRONIX_CONF_DATA})
    export KRONIX_PLUGINS_ENABLED=$(jq -r '.[].plugins_enabled' <<< ${KRONIX_CONF_DATA})
    export KRONIX_PLUGIN_FILE=$(jq -r '.[].plugin_file' <<< ${KRONIX_CONF_DATA})
    export KRONIX_SECRET_KEY_FILE=$(jq -r '.[].secret_key_file' <<< ${KRONIX_CONF_DATA})

    export KRONIX_DB_ENGINE=$(jq -r '.[].database.ENGINE' <<< ${KRONIX_CONF_DATA})
    export KRONIX_DB_NAME=$(jq -r '.[].database.NAME' <<< ${KRONIX_CONF_DATA})
    export KRONIX_DB_USER=$(jq -r '.[].database.USER' <<< ${KRONIX_CONF_DATA})
    export KRONIX_DB_PASSWORD=$(jq -r '.[].database.PASSWORD' <<< ${KRONIX_CONF_DATA})
    export KRONIX_DB_HOST=$(jq -r '.[].database.HOST' <<< ${KRONIX_CONF_DATA})
    export KRONIX_DB_PORT=$(jq -r '.[].database.PORT' <<< ${KRONIX_CONF_DATA})
  else
    echo "# POI03| No config file found: ${KRONIX_CONFIG_FILE}, using envs or defaults"

    if [ -n "${SETUP_DEBUG}" ]; then
      echo "# POI03| Print current envs"
      printenv | grep KRONIX_
      printenv | grep SETUP_
    fi

    export KRONIX_MEDIA_ROOT=${KRONIX_MEDIA_ROOT:-${DATA_DIR}/media}
    export KRONIX_STATIC_ROOT=${DATA_DIR}/static
    export KRONIX_BACKUP_DIR=${DATA_DIR}/backup
    export KRONIX_PLUGINS_ENABLED=true
    export KRONIX_PLUGIN_FILE=${CONF_DIR}/plugins.txt
    export KRONIX_SECRET_KEY_FILE=${CONF_DIR}/secret_key.txt
    export KRONIX_OIDC_PRIVATE_KEY_FILE=${CONF_DIR}/oidc.pem

    export KRONIX_DB_ENGINE=${KRONIX_DB_ENGINE:-sqlite3}
    export KRONIX_DB_NAME=${KRONIX_DB_NAME:-${DATA_DIR}/database.sqlite3}
    export KRONIX_DB_USER=${KRONIX_DB_USER:-sampleuser}
    export KRONIX_DB_PASSWORD=${KRONIX_DB_PASSWORD:-samplepassword}
    export KRONIX_DB_HOST=${KRONIX_DB_HOST:-samplehost}
    export KRONIX_DB_PORT=${KRONIX_DB_PORT:-123456}

    export SETUP_CONF_LOADED=true
  fi

  # For debugging pass out the envs
  echo "# POI03| Collected environment variables:"
  echo "# POI03|    KRONIX_MEDIA_ROOT=${KRONIX_MEDIA_ROOT}"
  echo "# POI03|    KRONIX_STATIC_ROOT=${KRONIX_STATIC_ROOT}"
  echo "# POI03|    KRONIX_BACKUP_DIR=${KRONIX_BACKUP_DIR}"
  echo "# POI03|    KRONIX_PLUGINS_ENABLED=${KRONIX_PLUGINS_ENABLED}"
  echo "# POI03|    KRONIX_PLUGIN_FILE=${KRONIX_PLUGIN_FILE}"
  echo "# POI03|    KRONIX_SECRET_KEY_FILE=${KRONIX_SECRET_KEY_FILE}"
  echo "# POI03|    KRONIX_DB_ENGINE=${KRONIX_DB_ENGINE}"
  echo "# POI03|    KRONIX_DB_NAME=${KRONIX_DB_NAME}"
  echo "# POI03|    KRONIX_DB_USER=${KRONIX_DB_USER}"
  if [ -n "${SETUP_DEBUG}" ]; then
    echo "# POI03|    KRONIX_DB_PASSWORD=${KRONIX_DB_PASSWORD}"
  fi
  echo "# POI03|    KRONIX_DB_HOST=${KRONIX_DB_HOST}"
  echo "# POI03|    KRONIX_DB_PORT=${KRONIX_DB_PORT}"
}

function create_initscripts() {

  # Make sure python env exists
  if test -f "${APP_HOME}/env"; then
    echo "# POI09| python environment already present - skipping"
  else
    echo "# POI09| Setting up python environment"
    sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && ${SETUP_PYTHON} -m venv env"
    sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && env/bin/pip install invoke wheel"

    # Check INSTALLER_EXTRA exists and load it
    if test -f "${APP_HOME}/INSTALLER_EXTRA"; then
      echo "# POI09| Loading extra packages from INSTALLER_EXTRA"
      source ${APP_HOME}/INSTALLER_EXTRA
    fi

    if [ -n "${SETUP_EXTRA_PIP}" ]; then
      echo "# POI09| Installing extra pip packages"
      if [ -n "${SETUP_DEBUG}" ]; then
        echo "# POI09| Extra pip packages: ${SETUP_EXTRA_PIP}"
      fi
      sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && env/bin/pip install ${SETUP_EXTRA_PIP}"
      # Write extra packages to INSTALLER_EXTRA
      echo "SETUP_EXTRA_PIP='${SETUP_EXTRA_PIP}'" >>${APP_HOME}/INSTALLER_EXTRA
    fi
  fi

  # Unlink default config if it exists
  if test -f "/etc/nginx/sites-enabled/default"; then
    echo "# POI09| Unlinking default nginx config\n# POI09| Old file still in /etc/nginx/sites-available/default"
    sudo unlink /etc/nginx/sites-enabled/default
    echo "# POI09| Unlinked default nginx config"
  fi

  # Create Kronix specific nginx config
  echo "# POI09| Stopping nginx"
  ${INIT_CMD} stop nginx
  echo "# POI09| Stopped nginx"
  echo "# POI09| Setting up nginx to ${SETUP_NGINX_FILE}"
  # Always use the latest nginx config; important if new headers are added / needed for security
  cp ${APP_HOME}/contrib/packager.io/nginx.prod.conf ${SETUP_NGINX_FILE}
  sed -i s/kronix-server:8000/localhost:6000/g ${SETUP_NGINX_FILE}
  sed -i s=var/www=opt/kronix/data=g ${SETUP_NGINX_FILE}
  # Start nginx
  echo "# POI09| Starting nginx"
  ${INIT_CMD} start nginx
  echo "# POI09| Started nginx"

  echo "# POI09| (Re)creating init scripts"
  # This resets scale parameters to a known state
  kronix scale web="1" worker="1"

  echo "# POI09| Enabling Kronix on boot"
  ${INIT_CMD} enable kronix
  echo "# POI09| Enabled Kronix on boot"
}

function create_admin() {
  # Create data for admin users - stop with setting SETUP_ADMIN_NOCREATION to true
  if [ "${SETUP_ADMIN_NOCREATION}" == "true" ]; then
    echo "# POI10| Admin creation is disabled - skipping"
    return
  fi

  if test -f "${SETUP_ADMIN_PASSWORD_FILE}"; then
    echo "# POI10| Admin data already exists - skipping"
  else
    echo "# POI10| Creating admin user data"

    # Static admin data
    export KRONIX_ADMIN_USER=${KRONIX_ADMIN_USER:-admin}
    export KRONIX_ADMIN_EMAIL=${KRONIX_ADMIN_EMAIL:-admin@example.com}

    # Create password if not set
    if [ -z "${KRONIX_ADMIN_PASSWORD}" ]; then
      openssl rand -base64 32 >${SETUP_ADMIN_PASSWORD_FILE}
      export KRONIX_ADMIN_PASSWORD=$(cat ${SETUP_ADMIN_PASSWORD_FILE})
    fi
  fi
}

function start_kronix() {
  echo "# POI15| Starting Kronix"
  ${INIT_CMD} start kronix
  echo "# POI15| Started Kronix"
}

function stop_kronix() {
  echo "# POI11| Stopping Kronix"
  ${INIT_CMD} stop kronix
  echo "# POI11| Stopped Kronix"
}

function update_or_install() {
  set -e

  # Set permissions so app user can write there
  chown ${APP_USER}:${APP_GROUP} ${APP_HOME} -R

  # Run update as app user
  echo "# POI12| Updating Kronix"
  sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && pip install wheel"
  sudo -u ${APP_USER} --preserve-env=$SETUP_ENVS bash -c "cd ${APP_HOME} && invoke update | sed -e 's/^/# POI12| u | /;'"

  # Make sure permissions are correct again
  echo "# POI12| Set permissions for data dir and media: ${DATA_DIR}"
  chown ${APP_USER}:${APP_GROUP} ${DATA_DIR} -R
  chown ${APP_USER}:${APP_GROUP} ${CONF_DIR} -R
}

function set_env() {
  echo "# POI13| Setting up Kronix config values"

  kronix config:set KRONIX_CONFIG_FILE=${KRONIX_CONFIG_FILE}

  # Changing the config file
  echo "# POI13| Writing the settings to the config file ${KRONIX_CONFIG_FILE}"
  # Media Root
  sed -i s=#media_root:\ \'/home/kronix/data/media\'=media_root:\ \'${KRONIX_MEDIA_ROOT}\'=g ${KRONIX_CONFIG_FILE}
  # Static Root
  sed -i s=#static_root:\ \'/home/kronix/data/static\'=static_root:\ \'${KRONIX_STATIC_ROOT}\'=g ${KRONIX_CONFIG_FILE}
  # Backup dir
  sed -i s=#backup_dir:\ \'/home/kronix/data/backup\'=backup_dir:\ \'${KRONIX_BACKUP_DIR}\'=g ${KRONIX_CONFIG_FILE}
  # Plugins enabled
  sed -i s=plugins_enabled:\ False=plugins_enabled:\ ${KRONIX_PLUGINS_ENABLED}=g ${KRONIX_CONFIG_FILE}
  # Plugin file
  sed -i s=#plugin_file:\ \'/path/to/plugins.txt\'=plugin_file:\ \'${KRONIX_PLUGIN_FILE}\'=g ${KRONIX_CONFIG_FILE}
  # Secret key file
  sed -i s=#secret_key_file:\ \'/etc/kronix/secret_key.txt\'=secret_key_file:\ \'${KRONIX_SECRET_KEY_FILE}\'=g ${KRONIX_CONFIG_FILE}
  # OIDC private key file
  sed -i s=#oidc_private_key_file:\ \'/etc/kronix/oidc.pem\'=oidc_private_key_file:\ \'${KRONIX_OIDC_PRIVATE_KEY_FILE}\'=g ${KRONIX_CONFIG_FILE}
  # Debug mode
  sed -i s=debug:\ True=debug:\ False=g ${KRONIX_CONFIG_FILE}

  # Database engine
  sed -i s=#\ ENGINE:\ Database\ engine.\ Selection\ from:=ENGINE:\ ${KRONIX_DB_ENGINE}=g ${KRONIX_CONFIG_FILE}
  # Database name
  sed -i s=#\ NAME:\ Database\ name=NAME:\ \'${KRONIX_DB_NAME}\'=g ${KRONIX_CONFIG_FILE}
  # Database user
  sed -i s=#\ USER:\ Database\ username\ \(if\ required\)=USER:\ ${KRONIX_DB_USER}=g ${KRONIX_CONFIG_FILE}
  # Database password
  sed -i s=#\ PASSWORD:\ Database\ password\ \(if\ required\)=PASSWORD:\ ${KRONIX_DB_PASSWORD}=g ${KRONIX_CONFIG_FILE}
  # Database host
  sed -i s=#\ HOST:\ Database\ host\ address\ \(if\ required\)=HOST:\ ${KRONIX_DB_HOST}=g ${KRONIX_CONFIG_FILE}
  # Database port
  sed -i s=#\ PORT:\ Database\ host\ port\ \(if\ required\)=PORT:\ ${KRONIX_DB_PORT}=g ${KRONIX_CONFIG_FILE}

  # Fixing the permissions
  chown ${APP_USER}:${APP_GROUP} ${DATA_DIR} ${KRONIX_CONFIG_FILE}

  echo "# POI13| Done setting up Kronix config values"
}

function set_site() {
  # Ensure IP is known
  if [ -z "${KRONIX_IP}" ]; then
    echo "# POI14| No IP address found - skipping"
    return
  fi

  # Check if KRONIX_SITE_URL in kronix config
  if [ -z "$(kronix config:get KRONIX_SITE_URL)" ]; then
    echo "# POI14| Setting up Kronix site URL"
    kronix config:set KRONIX_SITE_URL=http://${KRONIX_IP}
  else
    echo "# POI14| Site URL already set - skipping"
  fi
}

function final_message() {
  echo "# POI16| Printing Final message"
  echo -e "####################################################################################"
  echo -e "This Kronix install uses nginx, the settings for the webserver can be found in"
  echo -e "${SETUP_NGINX_FILE}"
  echo -e "Try opening Kronix with either\nhttp://localhost/ or http://${KRONIX_IP}/\n"
  echo -e "Admin user data:"
  echo -e "   Email: ${KRONIX_ADMIN_EMAIL}"
  echo -e "   Username: ${KRONIX_ADMIN_USER}"
  echo -e "   Password: ${KRONIX_ADMIN_PASSWORD}"
  echo -e "####################################################################################"
}


function update_checks() {
  echo "# POI08| Running upgrade"
  local old_version=$1
  local old_version_rev=$(echo ${old_version} | cut -d'-' -f1 | cut -d'.' -f2)
  local new_version=$(dpkg-query --show --showformat='${Version}' kronix)
  local new_version_rev=$(echo ${new_version} | cut -d'-' -f1 | cut -d'.' -f2)
  echo "# POI08| Old version is: ${old_version} | ${old_version_rev} - updating to ${new_version} | ${old_version_rev}"

  local ABORT=false
  function check_config_value() {
    local env_key=$1
    local config_key=$2
    local name=$3

    local value=$(kronix config:get ${env_key})
    if [ -z "${value}" ] || [ "$value" == "null" ]; then
      value=$(jq -r ".[].${config_key}" <<< ${KRONIX_CONF_DATA})
    fi
    if [ -z "${value}" ] || [ "$value" == "null" ]; then
      echo "# POI08| No setting for ${name} found - please set it manually either in ${KRONIX_CONFIG_FILE} under '${config_key}' or with 'kronix config:set ${env_key}=value'"
      ABORT=true
    else
      echo "# POI08| Found setting for ${name} - ${value}"
    fi
  }

  # Custom checks if old version is below 0.8.0
  if [ "${old_version_rev}" -lt "9" ]; then
    echo "# POI08| Old version is below 0.9.0 - You might be missing some configs"

    # Check for BACKUP_DIR and SITE_URL in KRONIX_CONF_DATA and config
    check_config_value "KRONIX_SITE_URL" "site_url" "site URL"
    check_config_value "KRONIX_BACKUP_DIR" "backup_dir" "backup dir"

    if [ "${ABORT}" = true ]; then
      echo "# POI08| Aborting - please set the missing values and run the update again"
      exit 1
    fi
    echo "# POI08| All checks passed - continuing with the update"
  fi
}
