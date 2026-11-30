# Release Checklist: 1.0.0

Tick each item when done. Items marked **owner** need the project owner's
decision or action; nothing on this list publishes anything by itself.

## A. Source

- [x] PR #22 (documentation) merged into `main`
- [x] PR #23 (dashboard wording) merged into `main`
- [x] PR #21 (accessibility) merged into `main`
- [x] PR #24 merged: reverts #20 (8-character minimum) and #19 (redis-py 8.2.0)
- [x] PR #20 and PR #19 are **not** in the release (their changes are reverted on `main`)
- [x] Tested commit `90dc626` (tree `a72ccc0`)
- [x] Release commit `b18dd9d539f5c17615ea88705c6123c29f4c2c36` (merge of PR #25); differs from the tested commit only in `CHANGELOG.md`, `README.md` and `docs/`
- [x] README, documentation index and known limitations updated for 1.0.0
- [x] No database migration since rc2 (schema version 10); `requirements.lock` identical to rc2
- [x] Tags `v1.0.0-rc1` (`7ec6ae2`) and `v1.0.0-rc2` (`4d096be`) unchanged

## B. Verification (evidence in [DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md))

- [x] Unit and integration tests
- [x] Rehearsal harness tests
- [x] Release rehearsals: backup, production configuration, reliability, mutation
- [x] Browser workflow tests (Playwright, Chromium)
- [x] Dependency audit (`pip-audit`) and static analysis (Bandit)
- [x] GitHub CI green on the release commit `b18dd9d` (run [46400854916](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/actions/runs/46400854916))
- [x] Accessibility and dashboard-wording regression tests fail on rc2 and pass on the release
- [x] Local staging acceptance with five accounts, full ticket lifecycle and simulated notifications (rc2 stack, 2026-11-30; the release adds template changes only)
- [x] Staging runbook as root on a fresh Ubuntu 24.04 VM (`staging-runbook` workflow) at `90dc626`: 46/46

## C. Release (owner approval required)

- [ ] **Owner** approves the release
- [ ] Create the annotated tag on the release commit:
      `git tag -a v1.0.0 b18dd9d539f5c17615ea88705c6123c29f4c2c36 -m "IT Helpdesk Ticketing System 1.0.0"` then `git push origin v1.0.0`
- [ ] Publish the GitHub release from `v1.0.0` with
      [RELEASE_NOTES_1.0.0.md](RELEASE_NOTES_1.0.0.md) as its text (not a pre-release)

## D. Pilot deployment (separate milestone, owner authorisation required)

Follow [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md):

- [ ] **Owner:** server, DNS name, certificate route, firewall
- [ ] **Owner:** off-server backup storage, alert destination, uptime monitor
- [ ] **Owner:** SMTP provider and sender domain (or keep simulated delivery for the pilot)
- [ ] **Owner:** named administrators and backup-key holders
- [ ] Install `v1.0.0` with [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md); new database, new administrator
- [ ] On-server acceptance A1–A15, including a reboot, an external TLS scan and a port scan
- [ ] Pilot administrator completes [UAT_CHECKLIST.md](UAT_CHECKLIST.md)

## E. Before internet-facing production

- [ ] Multi-factor authentication, or a written risk acceptance
- [ ] Independent security review or penetration test
- [ ] Pilot evidence reviewed and signed off
