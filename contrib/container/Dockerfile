# The Kronix dockerfile provides two build targets:
#
# production:
# - Required files are copied into the image
# - Runs Kronix web server under gunicorn
#
# dev:
# - Expects source directories to be loaded as a run-time volume
# - Runs Kronix web server under django development server
# - Monitors source files for any changes, and live-reloads server

FROM python:3.13-alpine3.20@sha256:40a4559d3d6b2117b1fbe426f17d55b9100fa40609733a1d0c3f39e2151d4b33 AS kronix_base

# Build arguments for this image
ARG commit_tag=""
ARG commit_hash=""
ARG commit_date=""

ARG data_dir="data"

ENV PYTHONUNBUFFERED=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV INVOKE_RUN_SHELL="/bin/ash"

ENV KRONIX_DOCKER="true"

# Kronix paths
ENV KRONIX_HOME="/home/kronix"
ENV KRONIX_DATA_DIR="${KRONIX_HOME}/${data_dir}"
ENV KRONIX_STATIC_ROOT="${KRONIX_DATA_DIR}/static"
ENV KRONIX_MEDIA_ROOT="${KRONIX_DATA_DIR}/media"
ENV KRONIX_BACKUP_DIR="${KRONIX_DATA_DIR}/backup"
ENV KRONIX_PLUGIN_DIR="${KRONIX_DATA_DIR}/plugins"

ENV KRONIX_BACKEND_DIR="${KRONIX_HOME}/src/backend"

# Kronix configuration files
ENV KRONIX_CONFIG_FILE="${KRONIX_DATA_DIR}/config.yaml"
ENV KRONIX_SECRET_KEY_FILE="${KRONIX_DATA_DIR}/secret_key.txt"
ENV KRONIX_OIDC_PRIVATE_KEY_FILE="${KRONIX_DATA_DIR}/oidc.pem"
ENV KRONIX_PLUGIN_FILE="${KRONIX_DATA_DIR}/plugins.txt"

# Worker configuration (can be altered by user)
ENV KRONIX_GUNICORN_WORKERS="4"
ENV KRONIX_BACKGROUND_WORKERS="4"

# Default web server address:port
ENV KRONIX_WEB_ADDR=0.0.0.0
ENV KRONIX_WEB_PORT=8000

LABEL org.opencontainers.image.vendor="kronix" \
      org.opencontainers.image.title="Kronix backend server" \
      org.opencontainers.image.description="Kronix is the open-source inventory management system" \
      org.opencontainers.image.url="https://kronix.org" \
      org.opencontainers.image.documentation="https://docs.kronix.org" \
      org.opencontainers.image.source="https://github.com/kronix/Kronix" \
      org.opencontainers.image.revision=${commit_hash} \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version=${commit_tag}


# Install required system level packages
RUN apk add --no-cache \
    git gettext py-cryptography \
    # Image format support
    libjpeg libwebp zlib \
    # Weasyprint requirements : https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#alpine-3-12
    py3-pip py3-pillow py3-cffi py3-brotli pango poppler-utils openldap \
    # Postgres client (note: backwards compatible with postgres server <= 16)
    postgresql16-client \
    # MySQL / MariaDB client
    mariadb-client mariadb-connector-c \
    && \
    # font support
    apk --update --upgrade --no-cache add fontconfig ttf-freefont font-terminus font-noto font-noto-cjk font-noto-extra \
    && fc-cache -f

EXPOSE 8000

RUN mkdir -p ${KRONIX_HOME}
WORKDIR ${KRONIX_HOME}

COPY contrib/container/requirements.txt base_requirements.txt
COPY src/backend/requirements.txt ./
COPY contrib/container/install_build_packages.sh .
RUN chmod +x install_build_packages.sh

# For ARMv7 architecture, add the piwheels repo (for cryptography library)
# Otherwise, we have to build from source, which is difficult
# Ref: https://github.com/kronix/Kronix/pull/4598
RUN if [ `apk --print-arch` = "armv7" ]; then \
    printf "[global]\nextra-index-url=https://www.piwheels.org/simple\n" > /etc/pip.conf ; \
    fi

COPY tasks.py contrib/container/gunicorn.conf.py contrib/container/init.sh ./
RUN chmod +x init.sh

ENTRYPOINT ["/bin/ash", "./init.sh"]

FROM kronix_base AS prebuild

ENV PATH=/root/.local/bin:$PATH
RUN ./install_build_packages.sh --no-cache --virtual .build-deps && \
    pip install --user --require-hashes -r base_requirements.txt --no-cache && \
    pip install --user --require-hashes -r requirements.txt --no-cache && \
    apk --purge del .build-deps

# Frontend builder image:
FROM prebuild AS frontend

RUN apk add --no-cache --update nodejs npm yarn bash
RUN npm install -g --ignore-scripts n@10.1.0
RUN bash -c "n lts"
RUN yarn config set network-timeout 600000 -g
COPY src ${KRONIX_HOME}/src
COPY tasks.py ${KRONIX_HOME}/tasks.py
RUN cd ${KRONIX_HOME} && invoke int.frontend-compile

# Kronix production image:
# - Copies required files from local directory
# - Starts a gunicorn webserver
FROM kronix_base AS production

ENV KRONIX_DEBUG=False

# As .git directory is not available in production image, we pass the commit information via ENV
ENV KRONIX_COMMIT_HASH="${commit_hash}"
ENV KRONIX_COMMIT_DATE="${commit_date}"

# use dependencies and compiled wheels from the prebuild image
ENV PATH=/root/.local/bin:$PATH
COPY --from=prebuild /root/.local /root/.local


# Copy source code
COPY src/backend/Kronix ${KRONIX_BACKEND_DIR}/Kronix
COPY src/backend/requirements.txt ${KRONIX_BACKEND_DIR}/requirements.txt
COPY --from=frontend ${KRONIX_BACKEND_DIR}/Kronix/web/static/web ${KRONIX_BACKEND_DIR}/Kronix/web/static/web

# Launch the production server
CMD gunicorn -c ./gunicorn.conf.py Kronix.wsgi -b 0.0.0.0:8000 --chdir ${KRONIX_BACKEND_DIR}/Kronix

FROM kronix_base AS dev

# Vite server (for local frontend development)
EXPOSE 5173

# Install packages required for building python packages
RUN ./install_build_packages.sh

RUN pip install --require-hashes -r base_requirements.txt --no-cache

# Install nodejs / npm / yarn

RUN apk add --no-cache --update nodejs npm yarn bash
RUN npm install -g --ignore-scripts n@10.1.0
RUN bash -c "n lts"
RUN yarn config set network-timeout 600000 -g

# The development image requires the source code to be mounted to /home/kronix/
# So from here, we don't actually "do" anything, apart from some file management

ENV KRONIX_DEBUG=True

# Location for python virtual environment
# If the KRONIX_PY_ENV variable is set, the entrypoint script will use it!
ENV KRONIX_PY_ENV="${KRONIX_DATA_DIR}/env"

WORKDIR ${KRONIX_HOME}

# Entrypoint ensures that we are running in the python virtual environment
ENTRYPOINT ["/bin/ash", "./contrib/container/init.sh"]

# Launch the development server
CMD ["invoke", "dev.server", "-a", "${KRONIX_WEB_ADDR}:${KRONIX_WEB_PORT}"]
