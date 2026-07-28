#!/usr/bin/bash

# Installs the ALSA Equalizer Web API as a systemd service, running as
# whichever user invoked this script (via sudo), not root.
# Usage: sudo bash install.sh

set -e

if [[ "$EUID" -ne 0 ]]; then
    echo "Run this script with sudo (installing a systemd unit requires root)." >&2
    exit 1
fi

echo "Installing dependencies (python3-cherrypy3, libasound2-plugin-equal, alsa-utils)..."
apt-get update -qq
apt-get install -y python3-cherrypy3 libasound2-plugin-equal alsa-utils

INSTALL_USER="${SUDO_USER:-$USER}"
INSTALL_GROUP="$(id -gn "$INSTALL_USER")"
INSTALL_HOME="$(getent passwd "$INSTALL_USER" | cut -d: -f6)"
INSTALL_DIR="$INSTALL_HOME/bin"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing eqctl for user '$INSTALL_USER' into '$INSTALL_DIR'"

mkdir -p "$INSTALL_DIR"
cp "$SCRIPT_DIR/app.py" "$INSTALL_DIR/app.py"
chown "$INSTALL_USER:$INSTALL_GROUP" "$INSTALL_DIR/app.py"
chmod 755 "$INSTALL_DIR/app.py"

if [[ ! -f "$INSTALL_DIR/eqctl.env" ]]; then
    echo "Set HTTP Basic Auth credentials for the eqctl web API/UI (used to log in"
    echo "at http://<host>:5000/ and required on every curl/eqclient.py call)."

    eqctl_user=""
    while [[ -z "$eqctl_user" || "$eqctl_user" == "changeme" ]]; do
        read -r -p "Username: " eqctl_user
        if [[ "$eqctl_user" == "changeme" ]]; then
            echo "'changeme' is the insecure template default - choose a real username." >&2
            eqctl_user=""
        fi
    done

    eqctl_pass=""
    while true; do
        read -r -s -p "Password: " eqctl_pass
        echo
        if [[ -z "$eqctl_pass" || "$eqctl_pass" == "changeme" ]]; then
            echo "'changeme' is the insecure template default - choose a real password." >&2
            continue
        fi
        read -r -s -p "Confirm password: " eqctl_pass_confirm
        echo
        if [[ "$eqctl_pass" != "$eqctl_pass_confirm" ]]; then
            echo "Passwords didn't match - try again." >&2
            continue
        fi
        break
    done

    cat > "$INSTALL_DIR/eqctl.env" <<EOF
EQCTL_USER=$eqctl_user
EQCTL_PASS=$eqctl_pass
EOF
    chown "$INSTALL_USER:$INSTALL_GROUP" "$INSTALL_DIR/eqctl.env"
    chmod 600 "$INSTALL_DIR/eqctl.env"
    echo "Credentials saved to $INSTALL_DIR/eqctl.env."
fi

sed \
    -e "s|__EQCTL_USER__|$INSTALL_USER|g" \
    -e "s|__EQCTL_GROUP__|$INSTALL_GROUP|g" \
    -e "s|__EQCTL_HOME__|$INSTALL_DIR|g" \
    "$SCRIPT_DIR/eqctl.service" > /etc/systemd/system/eqctl.service

systemctl daemon-reload
systemctl enable --now eqctl

echo "eqctl installed and started as '$INSTALL_USER'. Check status with: systemctl status eqctl"
