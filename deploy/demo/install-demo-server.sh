#!/bin/bash
# Install the PUBLIC DEMO on a new, dedicated Ubuntu 24.04 server.
#
# Run as root, on the server, from a clone of the release tag to install:
#
#   git clone --depth 1 --branch <tag> \
#       https://github.com/Venil-Chand/it-helpdesk-ticketing-system.git /root/helpdesk-src
#   cp /root/helpdesk-src/deploy/demo/demo-server.vars.example /root/helpdesk-staging.vars
#   nano /root/helpdesk-staging.vars                 # your hostname, email, tag, commit
#   bash /root/helpdesk-src/deploy/demo/install-demo-server.sh
#
# What it does: the base-system settings of docs/STAGING_RUNBOOK.md phase 1,
# then the runbook's own automated steps (the same blocks CI runs on a fresh
# VM for every change), with the differences in docs/DEMO_DEPLOYMENT.md: the
# demo settings, no administrator account, no off-server storage, and the
# demo sweep timer. All secrets are generated here and never printed.
#
# It refuses to run on a server that already has a helpdesk installed, so it
# can never turn a real installation into a demo. Updates use
# update-demo-server.sh instead.

set -euo pipefail

SRC=$(cd "$(dirname "$0")/../.." && pwd)
RUNBOOK=$SRC/docs/STAGING_RUNBOOK.md
VARS=/root/helpdesk-staging.vars

die() { echo "install-demo-server: $*" >&2; exit 1; }
step() { echo; echo "=== $* ==="; }
runbook() {
    step "runbook step: $1"
    bash -euo pipefail -c "$(python3 "$SRC/.github/scripts/runbook_steps.py" "$RUNBOOK" "$1")"
}

# --- refuse anything but a fresh, dedicated server -------------------------
[[ $EUID -eq 0 ]] || die "run as root"
grep -q '^VERSION_ID="24.04"' /etc/os-release || die "Ubuntu 24.04 is required"
[[ -f $VARS ]] || die "create $VARS first (see deploy/demo/demo-server.vars.example)"
[[ ! -e /etc/helpdesk/helpdesk.env && ! -e /opt/helpdesk/current \
   && ! -e /var/lib/helpdesk/helpdesk.db ]] \
    || die "a helpdesk is already installed here; use update-demo-server.sh"

# shellcheck disable=SC1090
. "$VARS"
for name in STAGING_HOST TLS_MODE ACME_EMAIL REPO_URL RELEASE_TAG RELEASE_COMMIT; do
    [[ -n ${!name:-} ]] || die "$name is not set in $VARS"
done
[[ $TLS_MODE == acme ]] || die "the public demo needs TLS_MODE=acme"
[[ $RELEASE_TAG != REPLACE* && ${#RELEASE_COMMIT} -eq 40 ]] \
    || die "set RELEASE_TAG and the 40-character RELEASE_COMMIT"
[[ $(git -C "$SRC" rev-parse HEAD) == "$RELEASE_COMMIT" ]] \
    || die "run this script from a clone of $RELEASE_TAG ($RELEASE_COMMIT)"
[[ -f $SRC/deploy/demo/helpdesk-demo.env.example ]] \
    || die "this release has no demo mode"

# The hostname must already point here, or Let's Encrypt cannot issue
resolved=$(getent ahostsv4 "$STAGING_HOST" | awk 'NR == 1 { print $1 }')
mine=$(ip -4 -o addr show scope global | awk '{ sub("/.*", "", $4); print $4 }')
[[ -n $resolved ]] && grep -qx "$resolved" <<< "$mine" \
    || die "$STAGING_HOST resolves to '${resolved:-nothing}', not to this server ($(echo $mine))"

# --- phase 1: base system (docs/STAGING_RUNBOOK.md) -------------------------
step "base system"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get -y -qq full-upgrade
apt-get install -y -qq unattended-upgrades ufw
dpkg-reconfigure -f noninteractive unattended-upgrades

# SSH: keys only (the provider installed the operator's key for root)
install -d -m 0755 /etc/ssh/sshd_config.d
printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin prohibit-password\n' \
    > /etc/ssh/sshd_config.d/10-helpdesk-demo.conf
sshd -t
systemctl reload ssh

# Firewall: SSH (rate limited), HTTP for Let's Encrypt and the redirect, HTTPS
ufw default deny incoming
ufw default allow outgoing
ufw limit 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

timedatectl set-ntp true
mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=1G\nMaxRetentionSec=30day\n' \
    > /etc/systemd/journald.conf.d/helpdesk.conf
systemctl restart systemd-journald

# 1 GB of swap on a 1 GB server, so a burst cannot kill a service
if [[ $(swapon --noheadings | wc -l) -eq 0 ]]; then
    fallocate -l 1G /swapfile && chmod 0600 /swapfile
    mkswap -q /swapfile && swapon /swapfile
    grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# --- phases 2-7: the runbook's own steps ------------------------------------
for name in vars-fixed packages python accounts release redis secrets; do
    runbook "$name"
done
# shellcheck disable=SC1090
. "$VARS"

# --- demo settings (DEMO_DEPLOYMENT.md, phase 7 addition) --------------------
step "demo settings"
grep -v '^#' "$REL/deploy/demo/helpdesk-demo.env.example" | grep . \
    >> /etc/helpdesk/helpdesk.env
install -d -o helpdesk -g helpdesk -m 0700 /var/lib/helpdesk/demo-sandboxes
grep -E '^(APP_ENV|TRUSTED_HOSTS|HELPDESK_DEMO_|NOTIFICATION_DELIVERY)=' /etc/helpdesk/helpdesk.env

# --- phases 8-11: units, empty database (no administrator), web, HTTPS, worker
for name in units database web caddy worker; do
    runbook "$name"
done

# --- phase 13 without off-server storage, plus the demo sweep -------------
step "backups, monitoring and demo sweep"
systemd-analyze verify /etc/systemd/system/helpdesk-demo-sweep.service \
    /etc/systemd/system/helpdesk-demo-sweep.timer
systemctl start helpdesk-backup
systemctl start helpdesk-backup-drill
systemctl enable --now helpdesk-backup.timer helpdesk-backup-drill.timer \
    helpdesk-ops-check.timer helpdesk-demo-sweep.timer
helpdesk-admin flask --app app demo-sweep
helpdesk-admin flask --app app ops-check || [[ $? -eq 1 ]]

# --- the site answers over HTTPS with a public certificate -----------------
step "HTTPS check"
for attempt in $(seq 1 60); do
    if curl -fsS --max-time 10 "https://$STAGING_HOST/healthz" > /dev/null 2>&1; then
        echo "https://$STAGING_HOST/healthz answers with a trusted certificate"
        break
    fi
    [[ $attempt -eq 60 ]] && die "no trusted HTTPS after 5 minutes: journalctl -u caddy"
    sleep 5
done
systemctl is-active helpdesk-web helpdesk-notifications redis-server caddy

echo
echo "Done. From your own computer run:"
echo "  python3 scripts/verify_public_demo.py https://$STAGING_HOST"
