# Release Notes: 1.0.1

**ARM64 support and a NZ$0 public demo.** A patch release of the [MIT-licensed](../LICENSE) IT Helpdesk.

- It runs on ARM64 (aarch64) servers such as Oracle Cloud's Always Free Ampere A1 VMs, as well as x86-64.
- It adds the tooling to host the public demo for free.
- The application itself is unchanged from 1.0.0: no migration (schema version 10), no dependency change (`requirements.lock` is identical), and no setting change.

## Changes since 1.0.0

* **ARM64 servers.** [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) chooses uv and the Python path for the server's processor. Each architecture has its own pinned checksum; the aarch64 one is verified against uv 0.10.4's published file. The same hash-pinned lock installs on both, because it already lists the aarch64 wheels of cffi, cryptography, MarkupSafe and wrapt.
* **Tested on ARM64 in CI.** The unit, browser and staging-runbook jobs, and the new demo-install job, run on GitHub's `ubuntu-24.04-arm` runners as well as x86-64.
* **Demo install, tested end to end.** The new `demo-install` workflow installs the public demo with `deploy/demo/install-demo-server.sh` on fresh x86-64 and ARM64 runners. It then:
  * checks the site from outside;
  * restarts every service;
  * updates to a new release;
  * confirms that a release which cannot start is rolled back automatically.
* **Fixes:**
  * `update-demo-server.sh` now rolls back when the new release fails to start (before, the failed start ended the script first).
  * `install-demo-server.sh` supports clouds that translate the public address (`PUBLIC_IP`), uses Oracle's own iptables rules, refuses root SSH when run through `sudo` from an ordinary account, and adds swap only below 2 GB of memory.
* **Free hosting documentation.** [DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md) covers Oracle Cloud Always Free with a DuckDNS name and Let's Encrypt:
  * the allowances, quoted from Oracle's documentation (2026-12-01);
  * the sign-up card and idle-instance conditions;
  * the console steps;
  * free monitoring, backup and recovery;
  * an evaluation of Render's free tier as the fallback.
* **Free uptime monitoring.** The new `demo-uptime` workflow checks the hosted demo once the `DEMO_URL` repository variable is set.

## Upgrading

* **From 1.0.0:** nothing to do on an existing x86-64 server; the application is unchanged. Updating is the usual release switch ([STAGING_RUNBOOK.md → Updating to a new release](STAGING_RUNBOOK.md#updating-to-a-new-release)).
* **New ARM64 server:** follow [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) as written; the runbook now picks the right builds itself.
* **Public demo on a new server:** [DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md).

## Verification summary

GitHub CI on the release branch (PR #28), on x86-64 and on ARM64:

| Check | x86-64 | ARM64 |
|---|---|---|
| Unit and integration tests, harness, pip-audit | 1,500 OK, 18 OK, clean | 1,500 OK, 18 OK, clean |
| Browser tests (Playwright, Chromium) | 24/24 | 24/24 |
| Staging runbook on a fresh Ubuntu 24.04 VM | 46/46 | 46/46 |
| Demo install from outside, after restarts and after an update; a broken release rolled back | 47/47 three times, then 48/48 | 47/47 three times, then 48/48 |

The public demo itself has **not** been deployed yet. It is not claimed until its address answers from outside.
