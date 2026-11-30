# Deployment Readiness: 1.0.0

Final release verification, 2026-11-30. **Local engineering is complete
and verified; real-server readiness is not yet established**, because no
server exists. This report keeps those two apart.

| | Verdict |
|---|---|
| Local demonstration | **Ready** |
| Controlled pilot | **Ready to install**: becomes ready to run once the on-server acceptance checks in §4 pass |
| Internet-facing production | **Not ready**: needs pilot evidence, MFA or a risk acceptance, and an independent security review |

## 1. What was tested

| Item | Value |
|---|---|
| Tested commit | `90dc626bc5b9b1fe4a803e95f5ba1073620d91f2` (`main` after PRs #22, #23, #24 and #21) |
| Source tree | ``a72ccc0399c7f014ddefe2bf6642579766403ef9`` |
| Release commit (tag target for `v1.0.0`) | `b18dd9d539f5c17615ea88705c6123c29f4c2c36` (merge of PR #25; adds this release documentation only; its application code, tests and deployment files are identical to the tested commit) |
| Changes since `v1.0.0-rc2` (`4d096be`) outside docs and tests | six page templates (accessibility names, dashboard wording) |
| Dependencies | `requirements.lock` identical to rc2 (Python 3.13, hash-pinned) |
| Database schema | version 10, no migration since rc2 |
| Not included | #20 (8-character minimum) and #19 (redis-py 8.2.0): merged, then reverted by #24 |

## 2. Automated evidence (local)

Run on 2026-11-30 on a clean `git archive` copy of a local merge commit
(`79a5025`) whose source tree is `a72ccc0…`, byte-identical to `90dc626`'s;
it was built before the pull requests were merged, and `origin/main`'s tree
was checked against it afterwards. Python 3.13.12, real Redis 7.0.15, with
no settings inherited from the shell. The same suites ran again in CI on
`90dc626` itself (§3).

| Suite | Command | Result |
|---|---|---|
| Unit and integration | `python -m unittest discover -s tests` | 1,453 OK, 1 skipped (`setfacl` not installed on the workstation; it runs in CI, where 1,453 ran with none skipped) |
| Rehearsal harness | `python -m unittest discover -s rehearsals/tests -t .` | 18 OK |
| Backup and restore rehearsal | `python -m rehearsals backup` | 32/32 |
| Production-configuration rehearsal | `python -m rehearsals production` | 26/26 |
| Reliability rehearsal | `python -m rehearsals reliability` | 26/26 |
| Mutation rehearsal (security mutants) | `python -m rehearsals mutation` | 28/28 (15 security mutants killed) |
| Browser workflows (Playwright 1.65.2, Chromium) | `python -m unittest discover -s e2e` | 17/17 |
| Dependency vulnerabilities | `pip-audit --strict --require-hashes -r requirements.lock` (2.10.1) | no known vulnerabilities |
| Static analysis | `bandit -r` application code (1.9.4) | 0 high; 13 medium and 10 low, all reviewed false positives (unchanged since rc2) |
| Regression tests for the fixes | `tests/test_accessible_names.py`, `tests/test_dashboard_labels.py` | pass; they fail on rc2 |

## 3. CI evidence (GitHub)

| Workflow | Commit | Result |
|---|---|---|
| Python Helpdesk CI (unit, browser, Caddy validation with 14 proxy checks) | `90dc626` | success, run [46387946302](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/actions/runs/46387946302): 1,453 unit tests OK and 18 harness tests OK, 17/17 browser tests, Caddy boundary checks 14/14 |
| Python Helpdesk CI on the release commit | `b18dd9d` | success, run [46400854916](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/actions/runs/46400854916): 1,453 unit tests OK and 18 harness tests OK, 17/17 browser tests, Caddy boundary checks 14/14 |
| Staging runbook as root on a fresh Ubuntu 24.04 VM | `90dc626` | success, run [46388034160](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/actions/runs/46388034160) (manual trigger): installed `90dc626` into `/opt/helpdesk/releases/`, 46/46 acceptance checks including service restarts, rollback switch and no secrets in the journal |

## 4. Real-server readiness

**No server has been provisioned and nothing has been deployed.** The
following can only be verified on the pilot server; the procedure is
[STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) and the decisions are in
[DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md).

| Area | Verified where | Still to verify on the server |
|---|---|---|
| systemd units, credentials, Redis ACL | CI VM as root | Start on boot; **reboot** returns everything unattended |
| HTTPS (Caddy) | CI with an internal CA; local loopback | Public certificate; external TLS scan |
| Firewall | Listening sockets only | Port scan from another machine: only 22, 80, 443 |
| Backups | Rehearsals; local staging | Real off-server share, including an unmounted-share alert |
| Alerts and monitoring | Alert unit runs (CI); `ops-check` | Alert reaches a person; external uptime monitor |
| Email | Simulated delivery; SMTP drill against a local fake server | Real provider, SPF/DKIM/DMARC, delivery to inboxes |
| Performance | Indicative figures from a workstation | Response times through TLS on the target hardware |
| Users | Automated browser acceptance | Pilot administrator's UAT checklist |

## 5. Local staging (for demonstration)

The isolated WSL staging stack (Gunicorn, Redis, notification worker on
`127.0.0.1:8765`, started with a helper outside the repository) runs
`v1.0.0-rc2`. Its 2026-11-30 acceptance (71 browser checks with five
accounts, full lifecycle, simulated notifications; SMTP drill 24/24) is
recorded in [STAGING_ACCEPTANCE_1.0.0-rc2.md](STAGING_ACCEPTANCE_1.0.0-rc2.md)
§6. 1.0.0 differs from it only in six templates, covered by the browser
tests and regression tests above. The staging stack, its database and its
credentials were left untouched by this verification.

## 6. Risks accepted for a pilot

* No multi-factor authentication (16-character minimum and breached-list check instead).
* Sign-in limits per client address, not per account.
* Single server and SQLite: up to 24 hours of data can be lost between nightly backups.
* No independent security review yet.

Full list: [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).
