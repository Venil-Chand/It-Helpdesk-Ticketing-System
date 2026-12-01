# Hosting the public demo

How to run the public demonstration ([PUBLIC_DEMO.md](PUBLIC_DEMO.md)) on one small Ubuntu 24.04 server. It reuses the tested [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) almost unchanged. CI runs that runbook as root on a fresh Ubuntu VM for every release. This page lists only the differences.

The demo server is **separate from any real helpdesk**: its own server, hostname, database, secret key, Redis password and backup key. Never copy an existing `.env`, `helpdesk.db`, credentials folder or backup key to it.

## What you need

| | Minimum | Notes |
|---|---|---|
| Server | 1 vCPU, 1 GB RAM (plus 1 GB swap), 25 GB SSD, Ubuntu 24.04 LTS x86-64 | Uses about 300 MB RAM: 2 Gunicorn workers, Redis, the notification worker and Caddy |
| Hostname | A DNS name you control, for example `helpdesk-demo.<your-domain>` | `A` (and `AAAA` if IPv6) record pointing at the server. Use a dedicated name: the demo sends HSTS (see the runbook's *HSTS* section) |
| Firewall | Inbound 22 (from your own address only), 80 and 443 | Port 80 is needed for Let's Encrypt and the redirect to HTTPS. Redis and Gunicorn listen on the server only |
| Certificate | Let's Encrypt, automatic through Caddy (`TLS_MODE=acme`) | Needs a contact email address |
| Uptime monitor | Any external HTTP check of `https://<host>/healthz` | Many providers include one; free external monitors also work |

No SMTP account and no off-server backup storage are needed (see *Backups* below).

## Install: the scripted way

[`deploy/demo/install-demo-server.sh`](../deploy/demo/install-demo-server.sh) does everything in the next section in one go:

- the base-system settings of runbook phase 1: keys-only SSH, the firewall, automatic security updates and swap
- then **the runbook's own marked steps**, the same blocks CI runs, with the demo differences

It refuses to run on a server that already has a helpdesk, so it cannot turn a real installation into a demo. It also refuses if the hostname does not resolve to the server.

```bash
# as root on the new server (Ubuntu 24.04), with the DNS record already in place
git clone --depth 1 --branch <tag> \
    https://github.com/Venil-Chand/it-helpdesk-ticketing-system.git /root/helpdesk-src
install -m 0600 /root/helpdesk-src/deploy/demo/demo-server.vars.example /root/helpdesk-staging.vars
nano /root/helpdesk-staging.vars      # hostname, ACME email, tag and its commit
bash /root/helpdesk-src/deploy/demo/install-demo-server.sh
```

Updates use [`update-demo-server.sh`](../deploy/demo/update-demo-server.sh). It follows the runbook's *Updating to a new release* and switches back to the previous release by itself if the new one is not ready within 60 seconds. The comments at the top of each script give the exact commands.

## Install: follow the staging runbook, with these changes

Use the runbook's variable file with `STAGING_HOST=<demo hostname>`, `TLS_MODE=acme`, `ACME_EMAIL=<your address>`, and `RELEASE_TAG`/`RELEASE_COMMIT` of the reviewed release that contains demo mode.

| Runbook phase | For the demo |
|---|---|
| 0–6 | As written. In phase 1, allow SSH only from your own address |
| 7 Secrets and settings | As written (all secrets generated **on the server**). Then append the demo block and create the demo folder, see below |
| 8 Units and database | As written, but **do not run `setup_accounts.py`**: the demo has no password sign-in, so no administrator is created. Keep the backup key step |
| 9–11 | As written. With the demo on, `/readyz` still answers `ready` |
| 12 Off-server storage | **Skip.** The demo keeps nothing worth restoring (see *Backups*) |
| 13 Backups and monitoring | As written: the nightly backup of the (empty) shared database keeps `ops-check` meaningful. Also enable the demo sweep timer, see below |
| 14 Pilot accounts | **Skip** |

### Phase 7 addition: turn the demo on

```bash
. /root/helpdesk-staging.vars
grep -q '^HELPDESK_DEMO_MODE=' /etc/helpdesk/helpdesk.env || \
    grep -v '^#' "$REL/deploy/demo/helpdesk-demo.env.example" | grep . \
        >> /etc/helpdesk/helpdesk.env
install -d -o helpdesk -g helpdesk -m 0700 /var/lib/helpdesk/demo-sandboxes
grep -E '^(APP_ENV|TRUSTED_HOSTS|HELPDESK_DEMO_|NOTIFICATION_DELIVERY)' /etc/helpdesk/helpdesk.env
```

`APP_ENV` must stay `production`: the demo runs with every production protection.

### Phase 13 addition: the sweep timer

```bash
systemd-analyze verify /etc/systemd/system/helpdesk-demo-sweep.service \
    /etc/systemd/system/helpdesk-demo-sweep.timer
systemctl enable --now helpdesk-demo-sweep.timer
helpdesk-admin flask --app app demo-sweep
```

Expected: `Removed 0 expired demo copies; 0 active (limit 100).`

## Check it from outside

From your own computer, not the server:

```bash
python3 scripts/verify_public_demo.py https://<demo hostname>
```

The script uses only the Python standard library and checks:

- the certificate, the redirect from `http://`, HSTS and the other security headers, and the session cookie flags
- that `/readyz` and private files are not served
- that password sign-in is refused
- for each role: the private copy, the banner, the simulated inbox, the role limits, read-only administration, refused password changes, and deletion on logout

It creates at most three private copies and deletes them again. Add `--rate-limit` once to confirm the start limit (this uses up your address's allowance for a minute). Every check must say `PASS`.

Then open the site in a browser, try each role on a phone-sized window, and check the external uptime monitor shows the site as up.

## Operating it

| Task | How |
|---|---|
| Is it healthy? | External monitor on `/healthz`. On the server: `systemctl status helpdesk-web helpdesk-notifications redis-server caddy` and `helpdesk-admin flask --app app ops-check` |
| How busy is it? | `helpdesk-admin flask --app app demo-sweep` prints the number of active copies |
| Restart | `systemctl restart helpdesk-web` (copies on disk survive; visitors stay signed in) |
| Reboot | Every unit is enabled and starts by itself; check with the verification script afterwards |
| Logs | `journalctl -u helpdesk-web` (one JSON line per request, no secrets); Caddy: `/var/log/caddy/helpdesk-access.log` (query strings and Referer removed) |
| Demo full ("busy") | Logged as `Demo refused a start`. Lower `HELPDESK_DEMO_TTL_MINUTES` or raise `HELPDESK_DEMO_MAX_SANDBOXES`, then `systemctl restart helpdesk-web` |
| Update to a new release | `deploy/demo/update-demo-server.sh` (automatic rollback if not ready), or the runbook's *Updating to a new release* by hand |
| Roll back | Runbook section *Rolling back*: switch the `current` symlink back and restart. If the newer release changed the schema, the demo's shared database can simply be recreated empty: it holds no visitor data |
| Turn the demo off | Remove the `HELPDESK_DEMO_*` lines, `systemctl restart helpdesk-web`, `systemctl disable --now helpdesk-demo-sweep.timer`, delete `/var/lib/helpdesk/demo-sandboxes` |
| Take it down | Runbook section *Tearing staging down*, then delete the server and the DNS record |

## Backups

The demo deliberately has **nothing to restore**. The fictional data is part of the code, and visitors' copies are disposable by design and deleted within an hour. A rebuilt server is a complete recovery. What is worth keeping is outside the server: the runbook variable file (no secrets in it) and your DNS and provider settings. The secrets can be regenerated.

The nightly encrypted backup of the shared database (phase 13) still runs. It keeps the monitoring meaningful. It is not an off-site backup and is not described as one.

A real installation is different: follow [BACKUP_AND_RESTORE.md](BACKUP_AND_RESTORE.md) with off-server storage and a weekly restore drill.

## Security checklist before announcing the URL

- [ ] `verify_public_demo.py` shows every check `PASS` from outside
- [ ] SSH: keys only, no root login, port 22 open to your address only
- [ ] `ss -tlnp` shows only Caddy on 80/443 and sshd on 22 listening publicly; Gunicorn on 127.0.0.1:8000; Redis on a Unix socket only
- [ ] `/etc/helpdesk/credentials/*` are mode 0600 root, generated on the server, and never copied anywhere
- [ ] `NOTIFICATION_DELIVERY=local` (the demo refuses to start otherwise)
- [ ] Unattended security updates are on (`unattended-upgrades`)
- [ ] The provider's billing alert or spending cap is set
