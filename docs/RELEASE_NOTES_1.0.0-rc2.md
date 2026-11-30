# Release Notes: 1.0.0-rc2

**Release candidate 2**, tag `v1.0.0-rc2`, commit `4d096be`
(GitHub prerelease). Supersedes `v1.0.0-rc1` (`7ec6ae2`), which **cannot
run under systemd as shipped** (see "Fixes" below). Everything in the
[1.0.0-rc1 notes](RELEASE_NOTES_1.0.0-rc1.md) still applies.

rc2 changes **no application behaviour** for users: no new screens, no
database migration (the schema stays at **version 10**), no new settings.
It makes the documented Ubuntu 24.04 deployment actually work and
repeatable.

## What changed since rc1

| Area | Change |
|---|---|
| Deployment | [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md): every command for a fresh Ubuntu 24.04 server, from base system to acceptance, update, rollback, restore and teardown |
| Python | Python 3.13 installed by a checksum-verified `uv` into `/opt/helpdesk/python` (Ubuntu 24.04 ships 3.12, which is left untouched) |
| Dependencies | `requirements.lock`: every package pinned **with hashes** for Python 3.13 / x86-64 Linux. CI, the rehearsals and the runbook install it with `--require-hashes`; CI fails if the lock no longer satisfies `requirements.txt` |
| Operator commands | `deploy/scripts/helpdesk-admin` runs `flask …` and `setup_accounts.py` as the `helpdesk` account through `systemd-run` with `LoadCredential=`, so secrets stay root-only (the rc1 instruction `sudo -u helpdesk -E flask …` could not read them) |
| Caddy | Installed from Caddy's official repository (signing key checked by fingerprint, version ≥ 2.7), validated as the `caddy` user |
| Backups | The backup unit may write to `/mnt/helpdesk-offsite`; `run-backup.sh` refuses an off-server folder that is not on a separately mounted filesystem (after making the local backup) |
| CI | New `staging-runbook` workflow: runs every marked runbook step as root on a disposable GitHub-hosted Ubuntu 24.04 VM, then 46 acceptance checks |

## Fixes (found by the staging runbook on a fresh VM)

1. **Redis would not start** with the shipped `deploy/redis/users.acl`:
   Redis refuses comments in an ACL file. The explanation moved into
   `redis-helpdesk.conf`; the ACL rules are unchanged.
2. **Every production unit refused its own secrets.** systemd's
   `LoadCredential=` hands a service a root-owned 0400 file with an ACL
   entry for the service account, which `stat` shows as 0440, and rc1's
   "private file" check rejected it. `secret_files.only_this_account_can_read`
   now reads the ACL and accepts the file only if no other account or group
   can read it. Covers `SECRET_KEY_FILE`, `RATELIMIT_STORAGE_URI_FILE`,
   `NOTIFICATION_SMTP_PASSWORD_FILE` and the backup key. 14 new tests in
   `tests/test_secret_file_acl.py`.

## Verification of this tag

| Check | Result |
|---|---|
| Unit and integration tests (Python 3.13.12) | **1,434 tests OK**, 1 skipped (`setfacl` not installed on the developer machine; runs in CI) |
| Rehearsal harness tests | 18 OK |
| Release rehearsals | backup 32/32, production configuration 26/26, reliability 26/26, mutation 28/28 |
| Browser tests (Playwright, Chromium) | **17/17** |
| Staging runbook workflow (GitHub Ubuntu 24.04 VM, as root) | 46/46 |
| Caddy proxy boundary (CI, real Caddy 2.11.9 + Gunicorn) | 14/14 |
| `pip-audit --strict` on `requirements.lock` | no known vulnerabilities (2026-11-29) |
| Local staging acceptance (WSL, live Gunicorn + Redis + worker) | 90/94; the 4 failures are accessibility defects, fixed for the next candidate. See [STAGING_ACCEPTANCE_1.0.0-rc2.md](STAGING_ACCEPTANCE_1.0.0-rc2.md) |

## Known issues in rc2

* **Accessibility:** the back-arrow links on four pages have no accessible
  name, the "Add a Note" text box has no label, and the change-password
  page has no heading element. Fixed in pull request #21
  (branch `fix/accessible-names`, awaiting review); not in this tag.
* **Dashboard wording:** a standard user's list is headed "All Tickets"
  although it shows only their own, and the status and priority filters
  both read "All". Fixed in pull request #23 (branch
  `fix/dashboard-labels`, awaiting review); not in this tag.
* Everything in [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## Status

**Not deployed.** No public server, DNS name, certificate or SMTP provider
exists. rc2 is suitable for a demonstration and for a **controlled pilot
once the conditions in [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md) are
met**. It is not approved for production.
