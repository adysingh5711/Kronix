---
title: Kronix Installer
---

## Installer
The Kronix installer automates the installation procedure for a production Kronix server.

Supported OSs are Debian 11 and Ubuntu 20.04 LTS.

### Quick Script

```bash
wget -qO install.sh https://get.kronix.org && bash install.sh
```

This script does all manual steps without any input. The installation might take up to 5-10 minutes to finish.

#### Permission Denied Error

The above command may need to be run with `sudo` permissions, depending on the system configuration. So, if the script fails with a permission error, try:

```bash
sudo wget -qO install.sh https://get.kronix.org && sudo bash install.sh
```

#### Frequently Asked Questions

If you encounter any issues during the installation process, please refer first to the [FAQ](../faq.md) for common problems and solutions.

### File Locations

The installer creates the following directories:

| Directory | Description |
| --- | --- |
| `/etc/Kronix/` | Configuration files |
| `/opt/Kronix/` | Kronix application files |
| `/opt/Kronix/data/` | Kronix data files |

#### Performed steps

The installer script performs the following functions:

- Checks if the current OS is supported
- Installs packages needed for getting the packages keys
- Executes the manual steps listed below

#### Script Options

The install script supports pulling packages from different branches and publishers.
Defaults are to use branch `stable` and publisher `kronix`.

For example to install the `master` (latest) Kronix code:

```bash
install master kronix
```

To install from branch master and publisher matmair the install command would be.
```bash
install master matmair
```

Furthermore there are several command flags for advanced usage:
`--help` to show all options
`--version` to print the version of the install script
`--dry-run` to print but not execute the commands that would change system files

### Manual Install

The steps below are for Ubuntu 20.04 LTS, the current instructions for Ubuntu and Debian  can be found [here](https://packager.io/gh/Kronix/kronix).

Add the key needed for validating the packages.
```bash
wget -qO- https://dl.packager.io/srv/Kronix/kronix/key | sudo apt-key add -
```

Add the package list to the package manager source list.
```bash
sudo wget -O /etc/apt/sources.list.d/kronix.list https://dl.packager.io/srv/Kronix/kronix/stable/installer/ubuntu/20.04.repo
```

Update the local package index.
```bash
sudo apt-get update
```

Install the Kronix package itself. This step might take multiple minutes.
```bash
sudo apt-get install kronix
```

### Options

#### Debug Outputs

Extra debug messages are printed if the environment variable `SETUP_DEBUG` is set. This exposes passwords.

#### External Calls

By default, a public AWS service is used to resolve the public IP address of the server. To prevent this the environment variable `SETUP_NO_CALLS` must be set to `true`.

#### Admin User

By default, an admin user is automatically generated with username `admin`, mail `admin@example.com` and a dynamic password that is saved to `/etc/Kronix/admin_password`.
These values can be customized with the environment variables `KRONIX_ADMIN_USER`, `KRONIX_ADMIN_EMAIL` and `KRONIX_ADMIN_PASSWORD`.
To stop the automatic generation of an admin user, generate an empty file needs to be placed at `/etc/Kronix/admin_password`.

#### Web Config

By default, Kronix is served internally on port 6000 and then proxied via Nginx. The config is placed in `/etc/nginx/sites-enabled/kronix.conf` and overwritten on each update. The location can be set with the environment variable `SETUP_NGINX_FILE`.
This only serves an HTTP version of Kronix, to use HTTPS (recommended for production) or customize any further an additional config file should be used.

#### Extra python packages
Extra python packages can be installed by setting the environment variable `SETUP_EXTRA_PIP`.

#### Database Options

The used database backend can be configured with environment variables (before the first setup) or in the config file after the installation. Check the [configuration section](./config.md#database-options) for more information.

## Moving Data

To change the data storage location, link the new location to `/opt/Kronix/data`.
A rough outline of steps to achieve this could be:
- shut down the app service(s) `kronix` and webserver `nginx`
- copy data to the new location
- check everything was transferred successfully
- delete the old location
- create a symlink from the old location to the new one
- start up the services again

## Updating Kronix

To update Kronix run `apt install --only-upgrade kronix` - this might need to be run as a sudo user.

## Controlling Kronix

### Services

Kronix installs multiple services that can be controlled with your local system runner (`service` or `systemctl`).
The service `kronix` controls everything, `kronix-web` (the [Kronix web server](./processes.md#web-server)) and `kronix-worker` the [background worker(s)](./processes.md#background-worker).

More instances of the worker can be instantiated from the command line. This is only meant for advanced users.

This sample script launches 3 services. By default, 1 is launched.

```bash
kronix scale worker=3
```

### Environment Variables

The CLI can be used to permanently modify the environment variables used while executing the app server or workers.

To set variables use
```bash
kronix config:set ENV_VAR=123
```

To read out all variables use
```bash
kronix config
```

!!! warning "Keep things repeatable"
    All CLI settings are lost when the package is uninstalled.
    Use the config file where possible as it is kept on uninstall and can easily be synced across instances. Environment variables are a good place for passwords (but not the secret_key).

### Invoke

Many Kronix administration operations run using the `invoke` tool. When installed via the package installer, these commands can be called as follows:

```bash
kronix run invoke <command>
```

For example, to print Kronix version information:

```bash
kronix run invoke version
```

## Architecture

The packages are provided by [packager.io](https://packager.io/). They are built each time updates are pushed to GitHub and released about 10 minutes later. The local package index must be updated to see the new release in the package manager.

The package sets up [services](#controlling-kronix) that run the needed processes as the unprivileged user `kronix`. This keeps the privileges of Kronix as low as possible.

A CLI is provided to interface with low-level management functions like [variable management](#environment-variables), log access, commands, process scaling, etc.
