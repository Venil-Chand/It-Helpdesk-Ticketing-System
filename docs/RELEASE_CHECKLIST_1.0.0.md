# Release Checklist: 1.0.0

Tick each item when done. Items marked **owner** need the project owner's
decision or action; nothing on this list publishes anything by itself.

## A. Source

- [x] PR #22 (documentation) merged into `main`
- [x] PR #23 (dashboard wording) merged into `main`
- [x] PR #21 (accessibility) merged into `main`
- [x] PR #24 merged: reverts #20 (8-character minimum) and #19 (redis-py 8.2.0)
- [x] PR #20 and PR #19 are **not** in the release (their changes are reverted on `main`)
- [x] Tested commit `90dc626` (tree `a72ccc0`); the release commit differs from it only in this release documentation
- [x] README, documentation index and known limitations updated for 1.0.0
- [x] No database migration since rc2 (schema version 10); `requirements.lock` identical to rc2
- [x] Tags `v1.0.0-rc1` (`7ec6ae2`) and `v1.0.0-rc2` (`4d096be`) unchanged
- [x] **Owner** chose to release 1.0.0 with the open-source license and the public demo mode (2026-12-01): license **MIT**; tag after PR #27
- [ ] **Owner** merges PR #27 (license, public demo mode, community files); the release commit is then `main` after #27, and PR #26 (which recorded `b18dd9d`) is closed as superseded
- [ ] GitHub CI green on the release commit, and the staging runbook workflow run on it

## B. Verification (evidence in [DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md))

- [x] Unit and integration tests
- [x] Rehearsal harness tests
- [x] Release rehearsals: backup, production configuration, reliability, mutation
- [x] Browser workflow tests (Playwright, Chromium)
- [x] Dependency audit (`pip-audit`) and static analysis (Bandit)
- [x] GitHub CI green on the release commit
- [x] Accessibility and dashboard-wording regression tests fail on rc2 and pass on the release
- [x] Local staging acceptance with five accounts, full ticket lifecycle and simulated notifications (rc2 stack, 2026-11-30; the release adds template changes only)
- [x] Staging runbook as root on a fresh Ubuntu 24.04 VM (`staging-runbook` workflow) at `90dc626`: 46/46
- [x] PR #27 branch: unit 1,500 OK, harness 18, browser 24/24, Caddy checks, pip-audit, staging runbook, release rehearsals, gitleaks, demo verifier 39/39 locally ([DEPLOYMENT_READINESS_1.0.0.md §7](DEPLOYMENT_READINESS_1.0.0.md#7-addendum-open-source-and-public-demo-27))

## C. Release (owner approval required)

- [ ] **Owner** approves the release
- [ ] Create the annotated tag on the release commit:
      `git tag -a v1.0.0 <release-commit> -m "IT Helpdesk Ticketing System 1.0.0"` then `git push origin v1.0.0`
- [ ] Publish the GitHub release from `v1.0.0` with
      [RELEASE_NOTES_1.0.0.md](RELEASE_NOTES_1.0.0.md) as its text (not a pre-release)

## D1. Public demo (owner authorisation required)

- [x] ~~DigitalOcean, Sydney, about US$6 a month~~: replaced by the owner on 2026-12-01 with a **strict NZ$0** plan. The host is Oracle Cloud Always Free (Ampere A1, ARM64, 1 OCPU / 6 GB, Ubuntu 24.04) with a free DuckDNS name and Let's Encrypt; Render free is the fallback ([DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md#hosting-it-for-nz0-oracle-cloud-always-free-arm64-and-duckdns))
- [ ] ARM64 support merged and released as `v1.0.1`. `v1.0.0`'s runbook pins the x86-64 uv build, so it cannot install on ARM64
- [ ] **Owner:** Oracle account (home region Sydney), VCN security list (80, 443), A1 instance with the deployment SSH key, and the DuckDNS name set to its public IP
- [ ] Install `v1.0.1` with `deploy/demo/install-demo-server.sh` ([DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md))
- [ ] `scripts/verify_public_demo.py https://<host>` from outside: every check passes; browser check on desktop and phone; reboot check
- [ ] Add the demo address to the README and the GitHub release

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
