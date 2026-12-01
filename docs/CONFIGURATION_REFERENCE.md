# Configuration Reference

Every setting the helpdesk reads, in one place. Settings are environment
variables; nothing is configured in code. In production, non-secret values
live in `/etc/helpdesk/helpdesk.env` (template:
[`deploy/helpdesk.env.example`](../deploy/helpdesk.env.example)), and
secrets are files handed to each service by systemd (see
[Secrets](#secrets)).

`APP_ENV=production` turns on every safety check. Outside production the
application starts with safe local defaults; in production a missing or
unsafe value **stops it from starting**, and the error names the variable,
never its value.

## Application (web, worker, CLI)

| Variable | Default | Production | Meaning |
|---|---|---|---|
| `APP_ENV` | `development` | `production` (required) | `development` reads `.env`; `testing` never reads `.env`; `production` checks everything below |
| `SECRET_KEY` / `SECRET_KEY_FILE` | — (required) | file, ≥ 32 characters, not a placeholder | Signs sessions and CSRF tokens. Changing it signs everyone out |
| `HELPDESK_DATABASE_PATH` | `<code folder>/helpdesk.db` | `/var/lib/helpdesk/helpdesk.db` | Absolute path of the SQLite file; keep it outside the code folder |
| `TRUSTED_HOSTS` | `localhost,127.0.0.1` | required, e.g. `helpdesk.example.org` | Accepted `Host` header names (comma-separated); others get 400 |
| `TRUSTED_PROXY_COUNT` | `0` | `1` | Number of reverse proxies in front of Gunicorn |
| `TRUSTED_PROXY_IPS` | — | `127.0.0.1` | Addresses whose `X-Forwarded-*` headers are believed. Must be set together with the count |
| `RATELIMIT_STORAGE_URI` / `_FILE` | `memory://` | required: `redis+unix://helpdesk:…@/run/redis/redis-server.sock` | Shared sign-in and password-change counters. `redis://` only to 127.0.0.1; `rediss://` (TLS) for another host |
| `RATELIMIT_SINGLE_PROCESS` | unset | only `1`, only with `memory://` and one worker | Declares that one process holds all counters |
| `FLASK_DEBUG` | off | must be off (refused) | Flask debugger |
| `FLASK_SKIP_DOTENV` | unset | — | Stops the `flask` CLI from loading `.env` (tests, staging) |

Fixed in code (not configurable): sessions last at most **8 hours**;
sign-in and password changes allow **5 POSTs per minute per client
address**; passwords **16–1,024 characters**, not on the common/breached
list, not containing the username; request bodies at most **1 MiB**.

## Public demo (only on a demonstration server)

Never set these on a real installation. Details: [PUBLIC_DEMO.md](PUBLIC_DEMO.md).

| Variable | Default | Meaning |
|---|---|---|
| `HELPDESK_DEMO_MODE` | off | `1` turns the public demo on; `0` or unset = off; anything else is refused |
| `HELPDESK_DEMO_DIR` | — (required in demo mode) | Absolute folder for visitors' private copies, outside the code folder (`/var/lib/helpdesk/demo-sandboxes`) |
| `HELPDESK_DEMO_TTL_MINUTES` | `60` | Lifetime of one copy, 5–240 |
| `HELPDESK_DEMO_MAX_SANDBOXES` | `100` | Copies that may exist at once, 1–1000 |
| `HELPDESK_DEMO_SOURCE_URL` | this repository | "Get the source code" link, plain `https://` only |

In demo mode `NOTIFICATION_DELIVERY` must be `local` or unset.

## Gunicorn (`deploy/gunicorn.conf.py`)

| Variable | Default | Meaning |
|---|---|---|
| `HELPDESK_BIND` | `127.0.0.1:8000` | Listen address. **Must be loopback**; anything else is refused |
| `WEB_CONCURRENCY` | `2` | Worker processes, 1–8. More than one requires Redis rate limits |
| `GUNICORN_TIMEOUT` | `30` | Seconds before a stuck worker is replaced |

## Notifications (worker only: `flask notifications-send`)

| Variable | Default | Meaning |
|---|---|---|
| `NOTIFICATION_DELIVERY` | `local` outside production; **required** in production | `local` writes simulated `.eml` files and never sends; `smtp` sends |
| `NOTIFICATION_SINK_DIR` | `<code>/instance/notification-sink` | `local` mode: where messages are written |
| `NOTIFICATION_BASE_URL` | unset (messages then have no link) | `https://host[/path]` for ticket links; `http://` accepted outside production |
| `NOTIFICATION_SENDER` | — | From address; required for `smtp` |
| `NOTIFICATION_SMTP_HOST` | — | `smtp` mode: required |
| `NOTIFICATION_SMTP_PORT` | 587 / 465 / 25 by security mode | |
| `NOTIFICATION_SMTP_SECURITY` | `starttls` | `starttls`, `ssl`, or `none` (only for a relay on this machine, never with credentials) |
| `NOTIFICATION_SMTP_USERNAME` | — | Requires the password |
| `NOTIFICATION_SMTP_PASSWORD` / `_FILE` | — | Secret |
| `NOTIFICATION_SMTP_TIMEOUT` | `20` | Seconds per connection and command, 1–120 |
| `NOTIFICATION_MAX_ATTEMPTS` | `5` | Deliveries that may have reached the server before giving up, 1–10 |
| `NOTIFICATION_RETRY_BASE_SECONDS` | `60` | First retry delay (doubles each time) |
| `NOTIFICATION_RETRY_MAX_SECONDS` | `3600` | Longest retry delay |
| `NOTIFICATION_MAX_AGE_HOURS` | `24` | Give up on anything older |
| `NOTIFICATION_LEASE_SECONDS` | `300` | How long one worker reserves a message; must exceed 4 × the SMTP timeout |

Details and event types: [NOTIFICATIONS.md](NOTIFICATIONS.md).

## Backups and monitoring

| Variable | Used by | Meaning |
|---|---|---|
| `HELPDESK_BACKUP_DIR` | backup commands, ops-check | Local backup folder: mode 0700, outside the code folder |
| `HELPDESK_BACKUP_KEY_FILE` | backup commands | Encryption key file (0600). Refused if it is inside the backup or code folders |
| `HELPDESK_BACKUP_OFFSITE_DIR` | `backup-transfer`, ops-check | Copy on other hardware, on a separately mounted filesystem |
| `HELPDESK_STATE_DIR` | worker, ops-check | Worker heartbeat file (`notification-worker.json`); default `<code>/instance/state` |

`ops-check` thresholds (fixed): backup older than 26 h is a warning; the
worker heartbeat is stale after **20 minutes**.

## Tests and rehearsals only

| Variable | Meaning |
|---|---|
| `HELPDESK_TEST_REDIS_URL` | Enables the shared-rate-limit tests against a disposable Redis (database is flushed) |
| `HELPDESK_REHEARSAL_REDIS_SERVER` | Path of a `redis-server` binary for `python -m rehearsals` |

## Secrets

Every secret can be given as `NAME_FILE` (the path of a file holding it)
instead of `NAME`; setting both is refused. Production refuses a secret
file that any other account can read; a systemd `LoadCredential=` file
(root-owned 0400 with an ACL for the service account) counts as private.

| Secret | File in production | Used by |
|---|---|---|
| `SECRET_KEY` | `/etc/helpdesk/credentials/secret-key` | web, worker, CLI |
| `RATELIMIT_STORAGE_URI` | `/etc/helpdesk/credentials/redis-uri` | web, CLI |
| `NOTIFICATION_SMTP_PASSWORD` | `/etc/helpdesk/credentials/smtp-password` (the two lines in `helpdesk-notifications.service` stay commented out until SMTP is chosen) | worker |
| backup key | `/etc/helpdesk/credentials/backup-key` (+ an **offline copy**) | backup units |

How to create them: [PRODUCTION_OPERATIONS.md §4](PRODUCTION_OPERATIONS.md#4-environment-variables-and-secrets).
