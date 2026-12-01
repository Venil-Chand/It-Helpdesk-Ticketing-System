# Release Notes: 1.0.0

**First stable release of the IT Helpdesk Ticketing System, and its first open-source release** under the [MIT License](../LICENSE). The Git tag `v1.0.0` and the GitHub release are created only after the owner approves [RELEASE_CHECKLIST_1.0.0.md](RELEASE_CHECKLIST_1.0.0.md). The release commit is the `main` commit that contains PR #27; the tag and the GitHub release name it. Verification is in [DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md).

**Status:** complete and verified for **local demonstration** and for a **public demo with fictional data** ([PUBLIC_DEMO.md](PUBLIC_DEMO.md)). An organisation's own installation is ready for a **controlled pilot** once it is installed on a real server and passes the on-server acceptance checks. It has not been used by a real organisation, and it is not approved for internet-facing production with real data (see "Before production" below).

## What the system does

| Area | Capabilities |
|---|---|
| Tickets | Raise, comment, assign to technicians or administrators, Open → In Progress → Resolved → Closed, full activity history, search, filters, pagination, CSV export |
| Response SLA | Due time by priority (Critical 1 h, High 4 h, Medium 24 h, Low 72 h, example values), first staff response recorded, SLA dashboard and filter |
| Accounts | Administrator creates accounts and sets roles, deactivates and reactivates, resets passwords; forced change of administrator-set passwords; command-line recovery |
| Security | scrypt hashing, 16–1,024-character passwords checked against a breached-password list, CSRF on every form, strict Content-Security-Policy, role and ownership checks on every route, 8-hour sessions revoked on logout or password change, sign-in limits shared through Redis that fail closed |
| Notifications | Queued with every ticket and account event; a worker delivers them with retries, to local files (simulated) or through SMTP |
| Operations | Gunicorn behind Caddy (HTTPS), systemd units, health and readiness endpoints, JSON logs, encrypted backups with an off-server copy and restore drills, `ops-check` monitoring with alerts |
| Public demo (optional) | `HELPDESK_DEMO_MODE=1`: "Explore the demo" as Employee, Technician or Administrator in a private, disposable copy of fictional data; password sign-in and account changes off; simulated inbox; rate limits and size caps |

## Changes since 1.0.0-rc2

* **Open source** (#27): MIT License, `SECURITY.md` (private vulnerability reporting), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `THIRD_PARTY_NOTICES.md` (SecLists attribution for the password blocklist), issue and pull-request templates.
* **Public demo mode** (#27). Off unless `HELPDESK_DEMO_MODE=1`; a normal installation is unchanged. Each visitor gets a private SQLite copy of fictional data, deleted on logout or after an hour, and nobody else sees it.
  * Password sign-in, password changes and every account change are refused for all roles.
  * Real email is refused.
  * Starting a demo and ticket changes are rate limited per address.
  * Copies are capped in number and size.
  * A simulated inbox shows the notifications.
  * Hosting: [DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md), with scripts that run the tested runbook steps, `scripts/verify_public_demo.py` for outside checks, and `helpdesk-demo-sweep.timer`.
* **Clearer rate-limit answer** (#27): a request over a limit gets a plain-text explanation and `Retry-After: 60` instead of the generic "Too Many Requests" page.
* **Accessibility fixes** (#21): accessible names for four icon-only back links, a label for the "Add a Note" box, a heading on the change-password page.
* **Clearer dashboard wording** (#23): a standard user's list is headed "My Tickets"; the filters read "All statuses", "All priorities" and "All SLA statuses".
* **Documentation** (#22, #25, #27): README overview, screenshots and quick demonstration, email switch-on checklist, release checklist, changelog, deployment-readiness report, demo documentation.

**No database migration** (schema stays at version 10) and no dependency changes: `requirements.lock` is identical to rc2's. No setting changes for an existing installation: the only new settings are the optional `HELPDESK_DEMO_*` ones.

### Not in this release

Two pull requests were merged on 2026-11-30 and **reverted before release** (#24):

* **#20, minimum password length 8:** without multi-factor authentication, 8 characters does not follow NIST SP 800-63B-4 for password-only sign-in. The minimum stays **16 characters**. The branch is kept for a later decision, together with MFA.
* **#19, redis-py 8.2.0:** cannot be installed with Flask-Limiter 4.1.1 (pip "ResolutionImpossible"); redis-py stays at 7.4.1.

## Upgrading

* **From 1.0.0-rc2:** deploy the new tag and restart the web service ([STAGING_RUNBOOK.md → Updating to a new release](STAGING_RUNBOOK.md#updating-to-a-new-release)). No migration and no configuration change are needed. Rolling back to rc2 is a switch of the `current` link.
* **From 1.0.0-rc1 or earlier:** follow the rc2 notes first (systemd credential and Redis ACL fixes).
* **New installation:** [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) on Ubuntu 24.04, or the quick local demonstration in the [README](../README.md).
* **Public demo server:** [DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md), on its own server. Never on a real installation.

## Verification summary

See [DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md), §3 and §7, for runs and logs. On the PR #27 branch, in GitHub CI and locally:

* Unit and integration tests: 1,500 OK (CI, with Redis)
* Rehearsal harness: 18 OK
* Release rehearsals: see §7
* Browser tests: 24/24 (17 workflow tests + 7 public-demo tests)
* Caddy configuration and proxy-boundary checks: green
* Staging runbook as root on a fresh Ubuntu 24.04 VM: all checks passed
* `pip-audit`: no known vulnerabilities
* `gitleaks` over the whole Git history: no secrets (4 reviewed false positives)
* `scripts/verify_public_demo.py` against a local demo: 39/39

## Before production

Verified locally and in CI. **Not yet verified on a real server:** public HTTPS certificate, firewall, reboot recovery, off-server backups, alert delivery, SMTP. **Not in place:** multi-factor authentication, an independent security review. See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md).
