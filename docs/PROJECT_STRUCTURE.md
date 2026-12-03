# Project structure

How the repository is organised, where to make a change, and how to work
on it in Visual Studio Code.

## Layout

```text
it-helpdesk-ticketing-system/
├── app.py                 Development entry point: "python app.py", "flask --app app ..."
├── wsgi.py                Production entry point for Gunicorn (wsgi:application)
├── helpdesk/              The Flask application package
│   ├── __init__.py        create_app(): settings, extensions, blueprints
│   ├── auth.py            Blueprints (the routes): signing in and out,
│   ├── account.py           your own account,
│   ├── admin.py             account administration and the audit log,
│   ├── dashboard.py         the ticket list, filters and SLA monitoring,
│   ├── tickets.py           creating, viewing and updating tickets,
│   ├── reports.py           CSV exports,
│   ├── health.py            /healthz and /readyz
│   ├── security.py        Security hooks, CSRF, rate limits, headers
│   ├── errors.py, logging_setup.py, readiness.py, clock.py, ticket_filters.py
│   ├── cli.py, backup_cli.py, notification_cli.py, ops_cli.py
│   │                      "flask --app app <command>" commands
│   └── demo.py, demo_data.py
│                          Optional public demo mode (off unless HELPDESK_DEMO_MODE=1)
├── notifications/         Email notifications: transactional outbox, worker, transports
├── accounts.py ... validation.py
│                          Domain and data modules (see the table below)
├── templates/             Jinja2 HTML templates
├── static/                style.css and app.js
├── security_data/         The offline common-password blocklist
├── tests/                 Unit and integration tests (unittest)
├── e2e/                   Browser tests (Playwright, headless Chromium)
├── rehearsals/            Release rehearsals, with their quick harness tests in rehearsals/tests/
├── scripts/               Maintainer scripts: blocklist build, public-demo verifier
├── deploy/                Caddy, Gunicorn, systemd, Redis, operator scripts, demo install
├── docs/                  Documentation (index: docs/README.md) and screenshots
├── website/               The project website (GitHub Pages): public/ is published,
│                          tools/ previews and checks it; not part of the application
├── .github/               CI workflows and their scripts, issue and PR templates, Dependabot
├── .vscode/               Shared VS Code settings, tasks and debug configurations
├── requirements.txt       Direct dependencies; requirements.lock pins every package with hashes
└── .env.example           Template for the local, gitignored .env
```

### Top-level modules

These modules hold the rules and the SQL, without web code. The
application, its command-line tools, the tests (which patch them by name),
the rehearsals and the deployment all import them from the top level, so
they stay there. Moving them into `helpdesk/` would change every import
without changing any behaviour.

| Module | Responsibility |
|---|---|
| `database.py` | Where the database lives (`HELPDESK_DATABASE_PATH`), connections, and the ticket, comment and SLA queries |
| `migrations.py` | Versioned, transaction-safe schema migrations |
| `accounts.py` | Account administration rules and SQL |
| `sla.py`, `sla_storage.py` | Response SLA targets and calculations; the one stored timestamp format |
| `validation.py` | Server-side validation of submitted form text |
| `csv_export.py` | CSV export helpers |
| `audit_archive.py` | Audit-log retention: archive and verify |
| `backups.py` | Encrypted, verified SQLite backups and restoration |
| `security_config.py` | Environment-aware security configuration |
| `secret_files.py` | Read a secret from an environment variable or a file |
| `proxy_trust.py` | When headers added by a reverse proxy can be believed |
| `setup_accounts.py` | Interactive account management from the command line |

### Where to make a change

| Change | Where |
|---|---|
| A page or a route | The blueprint in `helpdesk/`, and its template in `templates/` |
| Look and feel | `static/style.css`, `templates/base.html` |
| Browser behaviour | `static/app.js`. The Content Security Policy forbids inline scripts and styles. |
| The database schema | A new numbered migration in `migrations.py`, with tests in `tests/test_migrations.py` |
| A setting | `security_config.py` or `notifications/settings.py`, and [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) |
| A command-line tool | `helpdesk/*_cli.py` |
| Deployment | `deploy/` and [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md); CI runs the runbook on a fresh Ubuntu machine |
| The project website | `website/public/`, checked and published by `.github/workflows/pages.yml` ([website/README.md](../website/README.md)) |

### Local files that are never committed

`.gitignore` keeps these out of Git: `.venv/`, `.env`, databases (`*.db`),
`instance/` (simulated notification emails), backups and keys, and
`__pycache__/`. Keep runtime data, credentials and private configuration
outside the repository, or in these ignored paths.

## Working in Visual Studio Code

On Windows, keep the clone inside WSL (for example
`~/projects/it-helpdesk-ticketing-system`) and open it from a WSL terminal:

```bash
code ~/projects/it-helpdesk-ticketing-system
```

This needs VS Code's **WSL** extension (`ms-vscode-remote.remote-wsl`). The
window title then shows `[WSL: Ubuntu]`, and the terminal, Python and the
tests all run inside Linux.

The shared files in `.vscode/` contain no secrets and no machine-specific
paths:

- **settings.json** selects `.venv/bin/python`, enables the Test Explorer
  for `tests/`, and keeps the existing style: a 79-character ruler, LF line
  endings, no trailing spaces, and no automatic reformatting.
- **extensions.json** recommends WSL, Python, Pylance, the Python
  debugger, Ruff (lint warnings only), GitHub Actions and ShellCheck.
- **tasks.json** (Terminal > Run Task) holds the set-up, start, test and
  syntax-check commands from the README, CONTRIBUTING.md and
  DEVELOPER_REFERENCE.md, and the
  website's preview and checks.
- **launch.json** (Run and Debug) starts the application, the public
  demo with fictional data, the open test file, or a Flask command under the
  debugger.

First time in a new clone:

1. Run the task **Set up: create .venv and install the locked dependencies**.
2. Run the task **Set up: create .env with a new random SECRET_KEY**. The
   application, the debugger and the Test Explorer read `SECRET_KEY` from
   this gitignored file; it never overwrites an existing `.env`.
3. To use the application, run **App: initialise or upgrade the database
   (init-db)**, then **App: create or manage accounts (setup_accounts.py)**.
4. For the browser tests, run **Set up: install Chromium for the browser
   tests**. Chromium also needs system libraries, installed once with
   `sudo .venv/bin/python -m playwright install-deps chromium`.
