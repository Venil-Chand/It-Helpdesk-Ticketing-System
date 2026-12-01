# Public demo mode

The helpdesk has an optional **public demonstration mode** so that anyone can explore it in a browser without an account, a password or any real data. It is **off unless `HELPDESK_DEMO_MODE=1`**. A real installation never sets it, and with it off the application behaves exactly as before: no extra routes, pages, hooks or commands.

Code: [`helpdesk/demo.py`](../helpdesk/demo.py) (mode, routes, hooks) and [`helpdesk/demo_data.py`](../helpdesk/demo_data.py) (the fictional data). Tests: [`tests/test_public_demo.py`](../tests/test_public_demo.py) and [`e2e/test_public_demo_browser.py`](../e2e/test_public_demo_browser.py). Hosting: [DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md).

## What a visitor sees

1. The sign-in page shows **Explore the demo**, with three buttons: **Employee**, **Technician** and **Administrator**. There is no password form.
2. Choosing a role creates a **private copy** of a small fictional helpdesk for that visitor alone:
   - 8 accounts and 14 tickets covering every status and priority
   - comments, assignment history and an audit log
   - SLA timers in every state: within SLA, due soon, overdue, met and breached
3. The visitor uses the real application on that copy. They can raise tickets, reply, assign, change status, filter, search, export CSV and read the activity history. A **simulated inbox** (`/demo/inbox`) shows the email notifications the account would have received. The messages are built by the real notification code and marked `[SIMULATED]`.
4. A banner on every page says it is a public demo with fictional data and shows how long the copy has left. It links to the source code.
5. The copy is deleted when the visitor logs out, and in any case after `HELPDESK_DEMO_TTL_MINUTES` (default 60).

| Role chosen | Fictional account | Sees |
|---|---|---|
| Employee | `jordan.lee` (user) | Their own tickets only |
| Technician | `sam.tech` (technician) | Every ticket; can assign, change status and reply |
| Administrator | `demo.admin` (admin) | Everything a technician sees, plus the account list and audit log, **read-only** |

## Access model and safety rules

The demo **adds restrictions and never removes one**. Every role and ownership check of the real application still runs inside the copy.

| Risk | Control | Tested by |
|---|---|---|
| A visitor sees another visitor's data, or spam left by one | One SQLite file per visitor. `database.get_db()` is pointed at it for that visitor's requests only, through a context variable reset after every request. The shared database at `HELPDESK_DATABASE_PATH` holds no visitor data | `test_visitors_never_see_each_others_changes`, `test_the_request_hook_never_leaks_a_sandbox`, browser `test_two_visitors_never_see_each_others_work` |
| Persistent malicious content | Nothing a visitor writes is shown to anyone else, and the copy is deleted on logout or expiry. Output is still escaped by Jinja, and the strict CSP still applies | `test_logout_deletes_the_copy`, `test_expired_copy_signs_the_visitor_out_and_is_deleted` |
| Unauthorised administration or privilege escalation | Password sign-in is refused. The fictional accounts have random passwords nobody knows. Creating accounts, changing roles, (de)activating accounts, resetting passwords and changing your own password are all refused, even for the Administrator role. The server's command-line tools are not reachable from the web | `test_password_sign_in_is_refused`, `test_admin_account_changes_are_refused`, `test_password_changes_are_refused`, `test_roles_are_enforced_inside_the_copy` |
| Forged or tampered session | The cookie is signed with `SECRET_KEY`. The copy's name must match `<10 digits>-<32 hex>` and can only refer to a file inside `HELPDESK_DEMO_DIR`. A session without a copy is discarded | `test_forged_copy_names_are_never_opened`, `test_session_without_a_copy_is_discarded` |
| Automated abuse and excessive "accounts" | Starting a demo is limited to **5 per minute and 30 per hour per address**. At most `HELPDESK_DEMO_MAX_SANDBOXES` copies exist at once (default 100), and when the demo is full a friendly "busy" page is shown | `test_start_is_rate_limited_per_address`, `test_busy_demo_refuses_new_copies` |
| Spam tickets and resource exhaustion | Per address, per hour: 10 new tickets a minute (60 an hour), 20 comments a minute (120 an hour) and 30 ticket updates a minute (200 an hour). Each copy is capped at about 10 MB (`PRAGMA max_page_count`), and the existing request-size limits apply. A new copy is about 0.1 MB and takes about 20 ms to create | `test_sandbox_connections_are_size_capped` |
| Real email sent to strangers | The demo refuses to start with `NOTIFICATION_DELIVERY=smtp`. Notifications stay inside the visitor's copy, addressed to `example.com` accounts | `test_real_email_delivery_is_refused` |
| Weakening production security | Demo mode runs **with** `APP_ENV=production`: HTTPS only, Secure `__Host-` cookie, CSRF on every form (including "Explore" and logout), trusted hosts and proxies, and Redis rate limits that fail closed | `test_production_security_still_applies_in_demo_mode`, `test_start_requires_a_csrf_token`, `test_logout_requires_a_csrf_token` |
| Real personal data in the demo | All people, usernames and tickets are invented. Email addresses use `example.com` (RFC 2606) and client addresses use documentation ranges (RFC 5737). The sign-in page asks visitors not to type real personal information | `test_only_fictional_addresses_and_documentation_ips` |
| Unsafe configuration | Startup stops if `HELPDESK_DEMO_DIR` is missing, relative or inside the code folder, if a limit is out of range, if the source link is not plain `https://`, or if `HELPDESK_DEMO_MODE` is anything but `1` or `0` | `DemoSettingsTests` |

### Known limits (accepted for a demonstration)

- **The copy limit is per server, and slightly soft.** Two Gunicorn workers starting copies in the same instant can exceed `HELPDESK_DEMO_MAX_SANDBOXES` by one. Disk use stays bounded: about 10 MB per copy at most.
- **Many addresses can fill the demo.** An attacker with many IP addresses can keep it at its limit. Visitors then see "busy". No data is exposed and the server is not harmed. If that happens, lower the TTL or raise the limit.
- **Rate limits are per client address.** Visitors behind one corporate NAT share them.
- **Visitors' own text stays on the server until their copy expires.** That is at most `HELPDESK_DEMO_TTL_MINUTES`, plus up to 5 minutes until the next sweep. It is never shown to anyone else.
- **Bootstrap is loaded from cdnjs**, as in the normal application, so a visitor's browser contacts that CDN.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `HELPDESK_DEMO_MODE` | off | `1` turns the demo on; `0` or unset leaves it off; anything else stops startup |
| `HELPDESK_DEMO_DIR` | (required) | Absolute folder for the private copies, outside the code folder. In production: `/var/lib/helpdesk/demo-sandboxes` |
| `HELPDESK_DEMO_TTL_MINUTES` | `60` | Lifetime of one copy, from 5 to 240 |
| `HELPDESK_DEMO_MAX_SANDBOXES` | `100` | Copies that may exist at once, from 1 to 1000 |
| `HELPDESK_DEMO_SOURCE_URL` | this repository | The "Get the source code" link (plain `https://` only) |

A ready-made block is in [`deploy/demo/helpdesk-demo.env.example`](../deploy/demo/helpdesk-demo.env.example).

## Try it on your own computer

```bash
# in a clone, with the virtual environment active (see INSTALLATION.md)
export SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
export HELPDESK_DEMO_MODE=1
export HELPDESK_DEMO_DIR=/tmp/helpdesk-demo
flask --app app init-db
python app.py            # open http://127.0.0.1:5000 and pick a role
```

The shared database created by `init-db` stays empty; it exists only so that the startup and readiness checks pass.

## Operations

- **`flask --app app demo-sweep`** deletes expired copies and prints how many are active. [`helpdesk-demo-sweep.timer`](../deploy/systemd/helpdesk-demo-sweep.timer) runs it every 5 minutes. The application also refuses, and deletes, an expired copy as soon as its visitor returns.
- **Backups.** The demo has nothing worth backing up: the fictional data is code and the copies are disposable by design. Back up the server's configuration, not the copies. The shared database holds no visitor data. A real installation's backup procedure is unchanged ([BACKUP_AND_RESTORE.md](BACKUP_AND_RESTORE.md)).
- **Monitoring.** `/healthz` and `/readyz` work exactly as in production. The log line `Demo refused a start: N private copies already exist` means the demo is full. `Could not create a demo copy` means a disk or permission problem.
- **Turning the demo off.** Remove the `HELPDESK_DEMO_*` lines and restart the web service. Then delete the folder in `HELPDESK_DEMO_DIR`.

## The public demo is not a production installation

The hosted demo shows the software. It is **not** an organisation's helpdesk: it has no real users, no real email and no data worth keeping. An organisation installs its own copy, with its own database, administrator and passwords, by following [INSTALLATION.md](INSTALLATION.md) and [PRODUCTION_OPERATIONS.md](PRODUCTION_OPERATIONS.md), and never sets `HELPDESK_DEMO_MODE`.
