#!/bin/bash
# Install the PUBLIC DEMO on a disposable GitHub-hosted runner (x86-64 or
# ARM64) with deploy/demo/install-demo-server.sh, check it from the outside
# with scripts/verify_public_demo.py, survive a restart of every service,
# then exercise deploy/demo/update-demo-server.sh: a good release is switched
# to, and a release that cannot start is rolled back automatically.
#
# ONLY for a throwaway GitHub-hosted runner: it installs packages, creates
# accounts and starts services. It refuses to run anywhere else. Started by
# .github/workflows/demo-install.yml as root.
#
# CI-specific: the hostname helpdesk-demo.test in /etc/hosts (pointing at the
# runner's own non-loopback address, so Caddy sees a remote visitor), Caddy's
# internal CA instead of Let's Encrypt, the release taken from this checkout
# through local tags, and DEMO_INSTALL_CI=1 (no SSH, firewall or DNS changes).

set -euo pipefail

if [[ ${GITHUB_ACTIONS:-} != true || ${RUNNER_ENVIRONMENT:-} != github-hosted ]]; then
    echo "Refusing: this changes the whole system; it runs only on a" \
         "disposable GitHub-hosted runner." >&2
    exit 2
fi
[[ $EUID -eq 0 ]] || { echo "run as root" >&2; exit 2; }

REPO=$(cd "$(dirname "$0")/../.." && pwd)
HOST=helpdesk-demo.test
CA=/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt
VARS=/root/helpdesk-staging.vars
export DEMO_INSTALL_CI=1

diagnose() {
    echo "::group::diagnostics"
    systemctl --no-pager --failed || true
    for unit in redis-server caddy helpdesk-web helpdesk-notifications; do
        echo "--- $unit"
        journalctl -u "$unit" -n 30 --no-pager -o short-iso || true
    done
    echo "::endgroup::"
}
trap diagnose ERR

git config --global --add safe.directory "$REPO"
git config --global --add safe.directory "$REPO/.git"
git -C "$REPO" config user.name "demo install check"
git -C "$REPO" config user.email "ci@example.invalid"

ip=$(hostname -I | awk '{ print $1 }')
echo "$ip $HOST" >> /etc/hosts
echo "Runner: $(uname -m), $HOST -> $ip"

set_release() {
    local tag=$1 commit
    git -C "$REPO" tag -f "$tag" HEAD > /dev/null
    commit=$(git -C "$REPO" rev-parse HEAD)
    if [[ ! -f $VARS ]]; then
        umask 077
        cat > "$VARS" <<EOF
STAGING_HOST=$HOST
TLS_MODE=internal
ACME_EMAIL=ci@example.invalid
REPO_URL=file://$REPO
RELEASE_TAG=$tag
RELEASE_COMMIT=$commit
OFFSITE_MOUNT=/mnt/helpdesk-offsite
PUBLIC_IP=
EOF
        umask 022
    else
        sed -i -e "s|^RELEASE_TAG=.*|RELEASE_TAG=$tag|" \
               -e "s|^RELEASE_COMMIT=.*|RELEASE_COMMIT=$commit|" \
               -e "s|^REL=.*|REL=/opt/helpdesk/releases/$commit|" "$VARS"
    fi
    echo "$commit"
}

# Each outside check starts three demos from this one address, and the demo
# allows 5 starts a minute per address (Redis keeps the count across web
# restarts). So consecutive checks are kept at least 61 seconds apart, as
# separate visitors would be, rather than weakening the limit.
last_verify=0
verify() {
    local wait=$(( last_verify + 61 - $(date +%s) ))
    if [[ $wait -gt 0 ]]; then
        echo "(waiting ${wait}s for the per-minute demo-start limit to reset)"
        sleep "$wait"
    fi
    last_verify=$(date +%s)
    python3 "$REPO/scripts/verify_public_demo.py" "https://$HOST" \
        --cafile "$CA" --cert-min-days 0 "$@"
}

ready() {
    for _ in $(seq 1 30); do
        curl -fsS --cacert "$CA" "https://$HOST/healthz" > /dev/null 2>&1 && return 0
        sleep 2
    done
    return 1
}

# --- 1. install ------------------------------------------------------------
first=$(set_release demo-install-1)
echo "::group::install-demo-server.sh ($(uname -m))"
bash "$REPO/deploy/demo/install-demo-server.sh"
echo "::endgroup::"
file -L /opt/helpdesk/current/.venv/bin/python
/opt/helpdesk/current/.venv/bin/python -c 'import platform, cryptography, markupsafe, wrapt, cffi; print("venv:", platform.machine(), platform.python_version(), "cryptography", cryptography.__version__)'

echo "=== 2. verify from outside after the install"
verify

# --- 3. every service restarted --------------------------------------------
systemctl restart redis-server caddy helpdesk-web helpdesk-notifications
ready
echo "=== 3. verify after restarting every service"
verify

# --- 4. update to a good release -------------------------------------------
git -C "$REPO" commit -q --allow-empty -m "demo install check: a good release"
good=$(set_release demo-install-2)
echo "::group::update-demo-server.sh to a good release"
bash "$REPO/deploy/demo/update-demo-server.sh"
echo "::endgroup::"
test "$(readlink -f /opt/helpdesk/current)" = "/opt/helpdesk/releases/$good"
echo "=== 4. verify after updating to $good"
verify

# --- 5. update to a release that cannot start: it must roll back ----------
echo 'raise RuntimeError("deliberately broken release for the rollback check")' >> "$REPO/wsgi.py"
git -C "$REPO" commit -q -am "demo install check: a broken release"
broken=$(set_release demo-install-3)
echo "::group::update-demo-server.sh to a broken release (expected to roll back)"
set +e
bash "$REPO/deploy/demo/update-demo-server.sh"
status=$?
set -e
echo "::endgroup::"
test "$status" -eq 1
test "$(readlink -f /opt/helpdesk/current)" = "/opt/helpdesk/releases/$good"
ready
echo "=== 5. verify after the automatic rollback (still on $good, not $broken)"
verify --rate-limit

echo "All demo install checks passed on $(uname -m) (first release $first)."
