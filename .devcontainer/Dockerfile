# Dockerfile for the Kronix devcontainer

# In contrast with the "production" image (which is based on an Alpine image)
# we use a Debian-based image for the devcontainer

FROM mcr.microsoft.com/devcontainers/python:3.14-bookworm@sha256:63cafe9e1e040cf1b1253f2a4e51c4f88568568f920915df15465cf2f7360818

# Kronix paths
ENV KRONIX_HOME="/home/kronix"
ENV KRONIX_DATA_DIR="${KRONIX_HOME}/dev"
ENV KRONIX_STATIC_ROOT="${KRONIX_DATA_DIR}/static"
ENV KRONIX_MEDIA_ROOT="${KRONIX_DATA_DIR}/media"
ENV KRONIX_BACKUP_DIR="${KRONIX_DATA_DIR}/backup"
ENV KRONIX_PLUGIN_DIR="${KRONIX_DATA_DIR}/plugins"
ENV KRONIX_CONFIG_FILE="${KRONIX_DATA_DIR}/config.yaml"
ENV KRONIX_SECRET_KEY_FILE="${KRONIX_DATA_DIR}/secret_key.txt"
ENV KRONIX_OIDC_PRIVATE_KEY_FILE="${KRONIX_DATA_DIR}/oidc.pem"

# Required for running playwright within devcontainer
ENV DISPLAY=:0
ENV LIBGL_ALWAYS_INDIRECT=1

COPY contrib/container/init.sh ./
RUN chmod +x init.sh

# Install required base packages
RUN apt update && apt install -y \
   python3.11-dev python3.11-venv \
   postgresql-client \
   libldap2-dev libsasl2-dev \
   libpango1.0-0 libcairo2 \
   poppler-utils weasyprint

# Install packages required for frontend development
RUN apt install -y \
   yarn nodejs npm

# Update to the latest stable node version
RUN npm install -g n@10.1.0 --ignore-scripts && n lts

RUN yarn config set network-timeout 600000 -g

ENTRYPOINT ["/bin/bash", "./init.sh"]
