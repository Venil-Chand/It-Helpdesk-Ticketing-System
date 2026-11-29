# Staging Acceptance: 1.0.0-rc2

The final acceptance checklist for release candidate 2, with the evidence
from the local staging rehearsal on **2026-11-29**. Every result below was
produced by running the software; nothing is copied from earlier reports.

* **Release under test:** tag `v1.0.0-rc2`, commit `4d096be`, unmodified.
* **Where:** an isolated staging runtime on a developer workstation
  (Ubuntu 24.04.4 LTS on WSL2, x86-64, Python 3.13.12). It has its own
  disposable database, secret key, Redis, backup key and folders. No
  production or original project data was read or used.
* **What ran:** the real stack, bound to `127.0.0.1` only: Gunicorn with
  `deploy/gunicorn.conf.py` (2 workers), Redis 7.0.15 with the shipped
  configuration and restricted ACL user (Unix socket only, no TCP, no
  persistence), and the notification worker in **simulated** (local file)
  mode. No systemd units, no public ports, no SMTP.
* **What did not run here:** a real server, DNS name, certificate, firewall,
  systemd, off-server storage or SMTP provider. Those are listed in
  [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md).

Legend: ✅ passed · ⚠️ passed with a note · ❌ failed · ⏳ requires a real server

## 1. Automated test suites

| Suite | Command | Result |
|---|---|---|
| Unit and integration tests | `python -m unittest discover -s tests` | ✅ 1,434 OK, 1 skipped (`setfacl` not installed) |
| Rehearsal harness tests | `python -m unittest discover -s rehearsals/tests -t .` | ✅ 18 OK |
| Backup and restore rehearsal | `python -m rehearsals backup` | ✅ 32/32 |
| Production configuration rehearsal | `python -m rehearsals production` | ✅ 26/26 |
| Reliability rehearsal | `python -m rehearsals reliability` | ✅ 26/26 |
| Mutation rehearsal (security mutants killed) | `python -m rehearsals mutation` | ✅ 28/28 |
| Browser workflows (Playwright 1.65.2, Chromium) | `python -m unittest discover -s e2e` | ✅ 17/17 |
| Dependency vulnerabilities | `pip-audit --strict -r requirements.lock` | ✅ none known |
| Static security scan | `bandit -r` (application code) | ✅ 0 high; 25 medium/low reviewed, all false positives |
| Installed packages match `requirements.lock` | hash-checked install + version comparison | ✅ |
| Caddy HTTPS boundary (real Caddy 2.11.9, local CA, loopback only) | `.github/scripts/caddy-proxy-check.sh` | ✅ 9/9 checks that can run on loopback; the other 5 (access from another address, log contents) run in CI |
| Staging runbook as root on a fresh Ubuntu VM | `staging-runbook` workflow | ⏳ CI only (46/46 at `4d096be`); cannot run on a workstation |

## 2. Staging setup

| Check | Result |
|---|---|
| Launcher refuses to run unless the checkout is exactly `4d096be`, the database is the disposable file, no `.env` is on the search path and the secret file is private | ✅ |
| Database at schema version 10, no pending migrations, `integrity_check` ok, no foreign-key violations | ✅ |
| First administrator created by the real `setup_accounts.py` (password typed at its prompt; generated randomly, stored only in a 0600 file) | ✅ |
| Data, state, backups, off-site copy, notification sink, Redis socket: all inside the staging runtime; files 0600, folders 0700 | ✅ |
| `/healthz` 200; `/readyz` 200 with database, schema and rate-limit storage `ok` | ✅ |
| `ops-check` overall | ✅ OK (after the first backup and drill; CRITICAL "no backups exist" before, as designed) |

## 3. Browser acceptance against the live staging instance

A Playwright suite (94 checks) drove the running instance as an
administrator, a technician and two standard users, with random passwords
held only in memory.

| Area | Checks | Result |
|---|---|---|
| Authentication: redirect when signed out, wrong password and unknown user get the same message, admin sign-in, HttpOnly + SameSite=Lax cookie | 7 | ✅ 7/7 |
| Administration: create technician and users; server-side refusal of short, common and mismatched passwords, bad and duplicate usernames; new accounts must change password | 11 | ✅ 11/11 |
| Forced password change: nothing else reachable first; password containing the username refused; temporary password stops working | 7 | ✅ 7/7 |
| Ticket lifecycle: create, blank title refused, script in description shown as text, SLA row and due time, assignee list offers staff only, assign, In Progress, staff comment records the **first response**, requester reply, Resolved, Closed, timeline and `ticket_history` complete | 15 | ✅ 15/15 |
| Search and filters: keyword, status, priority, SLA state, SQL metacharacters harmless, ownership on dashboard and CSV export, staff see all | 11 | ✅ 11/11 |
| Authorization: other user's ticket 404; admin pages 403 for user and technician; forged status change and foreign comment refused; POST without CSRF token 400; admin cannot deactivate self; role change applies on next request; deactivation ends the session and blocks sign-in; reactivation; audit log has every account event and **no passwords** | 17 | ✅ 17/17 |
| Notifications: queued for every ticket event; worker processed all; recipients with an address `simulated`, without one `cancelled`; files marked `[SIMULATED]` with the ticket link; attempts recorded; **nothing emailed** | 6 | ✅ 6/6 |
| Error pages (404 with no internals, GET /logout 405, oversized body 413); mobile 375 px: no horizontal scroll on 4 pages, collapsed navigation; keyboard Tab order | 10 | ✅ 10/10 |
| Accessibility basics on 7 pages (labels, link and button names, headings, `lang`, landmarks) | 7 | ❌ 3/7 on rc2: four icon-only back links, an unlabelled comment box. Fixed in **PR #21**: 8/8 pages clean in Chromium, plus a new regression test |
| Logout; the old session cookie no longer works afterwards | 2 | ✅ 2/2 |
| No CSP violations or JavaScript errors on any page | 1 | ✅ |
| **Total on rc2** | **94** | **90 passed, 4 failed (accessibility only)** |

Session expiry after 8 hours, sessions surviving a restart, administrator
and command-line password recovery, CSRF from another site and SMTP failure
and retry handling are covered by the repository's browser suite (17/17)
with its controllable clock and fake SMTP server; they were not repeated
against staging, which has no SMTP server by design.

## 4. Operations and failure behaviour (live instance)

| Check | Result |
|---|---|
| A Gunicorn worker killed with SIGKILL is replaced; requests keep working | ✅ |
| Redis stopped: `/readyz` 503 with `rate_limit_storage: fail` and `Retry-After`; `/healthz` 200; sign-in **refused with 503** (fails closed); the log names the problem without the password | ✅ |
| Redis restarted: ready again and sign-in works **without restarting Gunicorn** | ✅ |
| Notification worker stopped with SIGTERM: finishes, writes a "stopped" heartbeat, exits 0 | ✅ |
| Notification worker killed with SIGKILL: `ops-check` reports it only once the heartbeat is 20 minutes old | ⚠️ by design; in production systemd restarts it at once and runs the alert unit |
| Encrypted backup created and verified, copied to the off-site folder and verified there | ✅ |
| Restoration drill (decrypt, checksum, integrity, foreign keys, schema, row counts, application queries, writable) | ✅ |
| Restore into a new file: row counts equal the live database in all 7 tables | ✅ |
| Wrong key, damaged and truncated backups, unsafe key locations, live restore while in use | ✅ backup rehearsal 32/32 |
| Database integrity after every drill | ✅ ok, 0 foreign-key violations |
| The original project and its database were not touched (metadata of `.env` and `helpdesk.db` identical; no file outside `.git/` changed) | ✅ |

## 5. Security controls reviewed

| Control | Evidence | Result |
|---|---|---|
| Password storage | scrypt (N=32768, r=8, p=1) for every account; passwords never logged or audited | ✅ |
| Password policy | 16–1,024 characters, common/breached list, username and pattern rules, the same check on all six paths | ✅ (8-character proposal: PR #20, a decision for the owner) |
| MFA | not implemented | ⚠️ known limitation |
| Sessions | HttpOnly, SameSite=Lax; `__Host-` + Secure behind HTTPS; 8 h maximum; revoked by logout, password change, deactivation | ✅ |
| CSRF | every POST; 400 without a token | ✅ |
| SQL injection | all values parameterised (Bandit findings reviewed) | ✅ |
| XSS | autoescaping; strict CSP with no inline script; no CSP violations seen | ✅ |
| Authorization | role checks on every route; ownership on tickets and exports | ✅ |
| Rate limiting | 5/min per address, shared in Redis across workers, fails closed | ✅ |
| Secrets | never in Git, the environment of production units or messages; private files enforced | ✅ |
| Backups | AES-256-GCM (encrypted and authenticated), key kept apart and refused in unsafe places | ✅ |
| Error handling | no tracebacks, paths or versions in responses; request ID for support | ✅ |
| Audit logging | account, sign-in and operational events, without secrets | ✅ |
| Independent penetration test | not performed | ⏳ |

## 6. Acceptance decision

| Use | Decision |
|---|---|
| Demonstration | **Accepted** |
| Controlled pilot | **Accepted with conditions**: merge PR #21 (accessibility) and cut a new candidate; complete the items in [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md) on the pilot server; decide PR #20 (password length) |
| Production | **Not accepted**: needs a real-server deployment with its acceptance checks, an off-server backup location, an SMTP decision, and an independent security review |

Signed off by: ______________________ (owner)  Date: __________
