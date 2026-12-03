# Troubleshooting Guide

Start with the two built-in checks; they name the problem far more often
than guessing does:

```bash
curl -s https://helpdesk.example.org/healthz      # "ok" = the process answers
sudo helpdesk-admin flask --app app ops-check     # OK / WARNING / CRITICAL per area
journalctl -u helpdesk-web -u helpdesk-notifications --since -1h
```

`/readyz` (from the server itself) shows which dependency is failing:
`{"checks":{"database":"ok","rate_limit_storage":"fail","schema":"ok"}}`.
Error messages name the setting involved but never its value.

Server-side messages and their meaning are also listed in
[PRODUCTION_OPERATIONS.md §13](PRODUCTION_OPERATIONS.md#13-troubleshooting);
installation problems in [INSTALLATION.md §8](INSTALLATION.md#8-common-installation-problems).

## Users and sign-in

| Symptom | Cause | Fix |
|---|---|---|
| "Invalid username or password" for a known user | Wrong password, or the account is **deactivated** (the message is the same on purpose) | Check *Users* in the admin pages; reset the password or reactivate |
| Sign-in answered with HTTP 429 (too many requests) | 5 sign-in POSTs per minute per address. Users behind one NAT share that limit; repeated test runs hit it too | Wait one minute. The counter lives in Redis and is shared by every worker |
| Sign-in refused with 503 "Signing in and changing passwords are temporarily unavailable" | **Redis is down**: sign-in and password changes fail closed | `systemctl status redis-server`; signed-in users keep working; sign-in recovers by itself when Redis returns (no restart needed) |
| User is sent to *Change password* and cannot leave | Password was set by an administrator; the user must choose their own | Expected: choose a new password |
| New password refused | Shorter than 16 characters, contains the username, a simple pattern, or on the common/breached list | Use a longer pass phrase |
| Everyone was signed out | `SECRET_KEY` changed, or the user's password was changed or reset, or 8 hours passed | Expected |
| Every administrator is locked out | — | `sudo helpdesk-admin flask --app app reset-password <name>` on the server ([ADMINISTRATOR_GUIDE.md](ADMINISTRATOR_GUIDE.md#if-every-administrator-is-locked-out)) |

## Pages and requests

| Symptom | Cause | Fix |
|---|---|---|
| 400 "This site must be accessed over HTTPS" | Request did not come through Caddy, or `TRUSTED_PROXY_IPS` does not match Caddy | Use the https:// name; check the proxy settings |
| 400 on a plain request | `Host` not in `TRUSTED_HOSTS` | Add the name, restart the web service |
| 400 after a form was open a long time | CSRF token expired with the session | Reload the page and submit again |
| 403 on an admin page | The account is not an administrator | Expected |
| 404 for a ticket that exists | A standard user can only open their own tickets | Expected |
| 413 | Request body over 1 MiB | Shorten the text |
| 503 "database schema is not ready" | Migrations not applied | `flask --app app db-status`, then `init-db --backup-to …` ([developer reference: migrations](DEVELOPER_REFERENCE.md#upgrading-an-existing-database)) |
| Pages unstyled | Browser cannot reach `cdnjs.cloudflare.com` | Allow it, or accept unstyled pages |
| A user quotes "reference 3f9c…" | The request ID of a server error | `journalctl -u helpdesk-web | grep 3f9c…` |

## Notifications

| Symptom | Cause | Fix |
|---|---|---|
| Nothing is emailed | `NOTIFICATION_DELIVERY=local` (the default): messages are **simulated** into `NOTIFICATION_SINK_DIR` | Expected until an SMTP provider is chosen |
| A notification is `cancelled` | The recipient has no email address | `flask --app app set-email <user> <address>` |
| Messages have no ticket link | `NOTIFICATION_BASE_URL` is not set | Set it to the public https:// address |
| `ops-check`: notification backlog / worker stale | Worker stopped or stuck. A killed worker is reported only after its heartbeat is **20 minutes** old | `systemctl status helpdesk-notifications` (systemd restarts it on failure and runs the alert unit) |
| Many `failed` after an SMTP outage | Retries exhausted (5 attempts, up to 24 h) | Fix SMTP, then `flask --app app notifications-requeue …` ([NOTIFICATIONS.md](NOTIFICATIONS.md)) |

## Backups

| Symptom | Cause | Fix |
|---|---|---|
| `ops-check`: CRITICAL "no backups exist" | New installation, or the backup timer is not enabled | `systemctl enable --now helpdesk-backup.timer`; run one backup by hand |
| `ops-check`: WARNING "no restoration drill has been recorded" | `backup-drill` never ran | `helpdesk-backup-drill.timer`, or run `backup-drill` once |
| `backup-generate-key`: "the key file must be outside the application folder" | A relative path resolves inside the code folder (`helpdesk-admin` runs there) | Give an **absolute** path outside the code and backup folders |
| "this backup was encrypted with a different key (key id …)" | Key rotated since the backup was made | Use the older key with `--key-file` |
| "the backup is damaged or has been altered" | Checksum mismatch | Do not use it; take the previous or off-server copy |
| `run-backup.sh`: off-server folder refused | The share is not mounted (the folder is on the root filesystem) | Mount it; the local backup was still made |
| Live restore refused: "another process is using the database" | Web or worker still running | Stop both services first ([BACKUP_AND_RESTORE.md](BACKUP_AND_RESTORE.md)) |

## Startup refusals (production)

The web service refuses to start rather than run unsafely. Typical causes:
weak or missing `SECRET_KEY`, missing `TRUSTED_HOSTS`, `FLASK_DEBUG` on,
in-memory rate limits with two workers, a non-loopback `HELPDESK_BIND`,
Redis unreachable or with the wrong password, an unmigrated database, or
a secret file readable by other accounts. The journal line names the
variable. All of these are exercised by the production rehearsal
([REHEARSALS.md](REHEARSALS.md)).

## Developers and test runs

| Symptom | Fix |
|---|---|
| Playwright cannot start Chromium (`libnss3.so`, `libasound.so.2`) | `playwright install --with-deps` (needs sudo); without sudo, extract `libnspr4`, `libnss3`, `libasound2t64` with `apt-get download` + `dpkg-deb -x` and set `LD_LIBRARY_PATH` |
| 8 shared-rate-limit tests skipped | Set `HELPDESK_TEST_REDIS_URL` to a disposable Redis |
| `test_a_real_acl_for_this_account_only` skipped | `setfacl` (package `acl`) is not installed |
| Repeated browser runs against one server start failing at sign-in | The real 5/minute limit; wait a minute between runs |
