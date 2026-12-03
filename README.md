# IT Helpdesk Ticketing System

[![Python Helpdesk CI](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/actions/workflows/python-ci.yml/badge.svg?branch=main)](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/actions/workflows/python-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A web application for running an IT support desk. Employees raise tickets, technicians assign, answer and resolve them against response deadlines, and administrators manage accounts and read the audit log. Built with Python, Flask and SQLite.

Built as a portfolio and practical learning project.

**[Website](https://venil-chand.github.io/it-helpdesk-ticketing-system/)** · **[Documentation](docs/README.md)** · **[Releases](https://github.com/Venil-Chand/it-helpdesk-ticketing-system/releases)** · **[Changelog](CHANGELOG.md)**

![The demo's sign-in page: choose to explore as an employee, a technician or an administrator](docs/screenshots/explore-the-demo.png)

## Features

- **Tickets**: raise a request with a priority, follow it from open to resolved, add notes, and see a history of every change that cannot be edited.
- **Response deadlines (SLA)**: each ticket gets a deadline for its first response from its priority (1, 4, 24 or 72 hours). The dashboard shows which tickets are on time, due soon or overdue.
- **Dashboard**: search, filter by status, priority and deadline, page through the results, and export them to CSV.
- **Roles**: employees see only their own tickets; technicians and administrators work the whole queue; only active staff can be assigned a ticket.
- **Accounts**: administrators create accounts, change roles, deactivate accounts and reset passwords in the browser. Accounts are never deleted, and every change and sign-in is recorded in an audit log.
- **Email notifications**: ticket and account events are queued and sent by a separate worker, with retries.
- **Security**: hashed passwords with a 16-character minimum and a check against common and breached passwords, CSRF protection on every form, a strict Content Security Policy, role and ownership checks on the server, and rate-limited sign-in.
- **Ready for a server**: Gunicorn behind Caddy for HTTPS, Redis for shared sign-in limits, encrypted backups with a restore drill, and systemd services, with a tested Ubuntu 24.04 runbook.

## Screenshots

All screenshots show the public demo mode with fictional data.

| | |
|---|---|
| ![Technician dashboard with ticket counts, response-SLA summary and the ticket list](docs/screenshots/technician-dashboard.png) | ![A ticket with its SLA status, notes, assignment form and activity history](docs/screenshots/ticket-detail.png) |
| **Technician dashboard**: ticket counts, deadlines, filters and search | **A ticket**: deadline, notes, assignment and history |
| ![An employee's dashboard showing only their own tickets](docs/screenshots/employee-dashboard.png) | ![The simulated inbox with notification emails](docs/screenshots/simulated-inbox.png) |
| **Employee view**: only their own tickets | **Notifications**: the emails each event sends |
| ![The administrator's account list, read-only in the demo](docs/screenshots/admin-users.png) | ![The audit log of account changes and sign-ins](docs/screenshots/audit-log.png) |
| **Account administration** | **Audit log**: account changes and sign-ins |

<p align="center"><img src="docs/screenshots/phone-dashboard.png" alt="The dashboard on a phone-sized screen" width="260"></p>

## User roles

| Role | Can |
|---|---|
| Employee (the *user* role) | Raise tickets, and follow and comment on their own tickets |
| Technician | Work on every ticket: assign it, change its status and add notes |
| Administrator | Everything a technician can do, plus manage accounts and read the audit log |

## Quick local demonstration

On Linux or WSL2 with Python 3.13:

```bash
git clone https://github.com/Venil-Chand/it-helpdesk-ticketing-system.git
cd it-helpdesk-ticketing-system
python3 -m venv .venv && source .venv/bin/activate
pip install --require-hashes -r requirements.lock
cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # set this as SECRET_KEY in .env
flask --app app init-db
python setup_accounts.py    # choose the administrator's password
python app.py               # open http://127.0.0.1:5000
```

Sign in as `admin`, create a technician and an employee under **Users**, then raise a ticket as the employee. In development no email is ever sent: `flask --app app notifications-send` writes the messages as files to `instance/notification-sink/`.

Every step, with troubleshooting, is in the [installation guide](docs/INSTALLATION.md). To explore with ready-made fictional tickets and accounts instead, run the [public demo mode](docs/PUBLIC_DEMO.md#try-it-on-your-own-computer).

## Built with

Python 3.13, Flask 3.1, SQLite, Jinja2 and Bootstrap 5.3; Gunicorn, Caddy, Redis and systemd on the server. Tested with `unittest` and Playwright.

## Documentation

| To | Read |
|---|---|
| Install and configure it | [Installation](docs/INSTALLATION.md), [configuration reference](docs/CONFIGURATION_REFERENCE.md) |
| Use it | [User guide](docs/USER_GUIDE.md), [technician guide](docs/TECHNICIAN_GUIDE.md), [administrator guide](docs/ADMINISTRATOR_GUIDE.md) |
| Run it on a server | [Staging runbook](docs/STAGING_RUNBOOK.md), [production operations](docs/PRODUCTION_OPERATIONS.md), [backup and restore](docs/BACKUP_AND_RESTORE.md) |
| Fix a problem | [Troubleshooting](docs/TROUBLESHOOTING.md) |
| Know what it does not do | [Known limitations](docs/KNOWN_LIMITATIONS.md) |
| Understand how it works | [Developer reference](docs/DEVELOPER_REFERENCE.md), [project structure](docs/PROJECT_STRUCTURE.md) |

Everything else is in the [documentation index](docs/README.md).

## Project status

**Version 1.0.1** ([release notes](docs/RELEASE_NOTES_1.0.1.md)). It is ready for a controlled pilot on a real server ([readiness report](docs/DEPLOYMENT_READINESS_1.0.0.md)). More than 1,500 automated tests, including browser tests, run on every change. It has not been used by a real organisation, independently audited or penetration-tested.

## How AI assistance was used

This project was built with AI-assisted engineering. The author directed the work: what to build, the requirements, the security rules and the release decisions. Much of the code, the tests and the documentation was drafted with an AI coding assistant (Anthropic's Claude, through Claude Code). Commits it helped write carry a `Co-Authored-By` trailer.

Every change went through a pull request with automated CI: unit, browser and release-rehearsal tests, dependency audit and configuration checks. The test results, not the assistant, are the evidence that the software works. The author reviewed, merged and released the changes.

## Contributing and security

Bug reports and focused pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and the [code of conduct](CODE_OF_CONDUCT.md). Please report vulnerabilities privately, as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 Venil Chand. You may use, change and share it, including commercially, as long as the copyright and license notice stay with it. It comes with no warranty. Third-party components and data are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
