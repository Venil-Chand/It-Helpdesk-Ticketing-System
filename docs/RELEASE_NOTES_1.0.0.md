# Release Notes: 1.0.0

**First stable release of the IT Helpdesk Ticketing System.** The Git tag
`v1.0.0` and the GitHub release are created only after the owner approves
[RELEASE_CHECKLIST_1.0.0.md](RELEASE_CHECKLIST_1.0.0.md). Release commit
`b18dd9d` (tested commit `90dc626`, identical except for this
documentation; verification in
[DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md)).

**Status:** complete and verified for **local demonstration**, and ready
for a **controlled pilot** once it is installed on a real server and passes
the on-server acceptance checks. **Not yet deployed anywhere**; not
approved for internet-facing production (see "Before production" below).

## What the system does

| Area | Capabilities |
|---|---|
| Tickets | Raise, comment, assign to technicians or administrators, Open → In Progress → Resolved → Closed, full activity history, search, filters, pagination, CSV export |
| Response SLA | Due time by priority (High 4 h, Medium 24 h, Low 72 h, example values), first staff response recorded, SLA dashboard and filter |
| Accounts | Administrator creates accounts and sets roles, deactivates and reactivates, resets passwords; forced change of administrator-set passwords; command-line recovery |
| Security | scrypt hashing, 16–1,024-character passwords checked against a breached-password list, CSRF on every form, strict Content-Security-Policy, role and ownership checks on every route, 8-hour sessions revoked on logout or password change, sign-in limits shared through Redis that fail closed |
| Notifications | Queued with every ticket and account event; a worker delivers them with retries, to local files (simulated) or through SMTP |
| Operations | Gunicorn behind Caddy (HTTPS), systemd units, health and readiness endpoints, JSON logs, encrypted backups with an off-server copy and restore drills, `ops-check` monitoring with alerts |

## Changes since 1.0.0-rc2

* **Accessibility fixes** (#21): accessible names for four icon-only back
  links, a label for the "Add a Note" box, a heading on the change-password
  page.
* **Clearer dashboard wording** (#23): a standard user's list is headed
  "My Tickets"; the filters read "All statuses", "All priorities" and "All
  SLA statuses".
* **Documentation** (#22 and this release): README overview and quick
  demonstration, email switch-on checklist, release checklist, changelog,
  deployment-readiness report.

Only six page templates changed in the application since rc2. **No database
migration** (schema stays at version 10), no new settings, no dependency
changes (`requirements.lock` is identical to rc2's).

### Not in this release

Two pull requests were merged on 2026-11-30 and **reverted before release**
(#24):

* **#20, minimum password length 8:** without multi-factor authentication,
  8 characters does not follow NIST SP 800-63B-4 for password-only sign-in.
  The minimum stays **16 characters**. The branch is kept for a later
  decision, together with MFA.
* **#19, redis-py 8.2.0:** cannot be installed with Flask-Limiter 4.1.1
  (pip "ResolutionImpossible"); redis-py stays at 7.4.1.

## Upgrading

* **From 1.0.0-rc2:** deploy the new tag and restart the web service
  ([STAGING_RUNBOOK.md → Updating to a new release](STAGING_RUNBOOK.md#updating-to-a-new-release)). No migration and
  no configuration change are needed; rolling back to rc2 is a switch of
  the `current` link.
* **From 1.0.0-rc1 or earlier:** follow the rc2 notes first (systemd
  credential and Redis ACL fixes).
* **New installation:** [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) on Ubuntu
  24.04, or the quick local demonstration in the [README](../README.md).

## Verification summary

Tested commit `90dc626` (source tree `a72ccc0`), 2026-11-30; GitHub CI
repeated on the release commit `b18dd9d` with the same results:

* Unit and integration tests: 1,453 OK (CI; locally 1 skipped because
  `setfacl` is not installed on the workstation)
* Rehearsal harness: 18 OK; release rehearsals 112/112 (backup 32,
  production 26, reliability 26, mutation 28, 15 security mutants killed)
* Browser tests: 17/17; Caddy proxy-boundary checks: 14/14
* Staging runbook as root on a fresh Ubuntu 24.04 VM: 46/46
* `pip-audit`: no known vulnerabilities; Bandit: no high-severity findings

Full evidence: [DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md).

## Before production

Verified locally and in CI; **not yet verified on a real server**: public
HTTPS certificate, firewall, reboot recovery, off-server backups, alert
delivery, SMTP. **Not in place:** multi-factor authentication, an
independent security review. See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)
and [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md).
