# IT Helpdesk 1.0 Documentation

Documentation for release **1.0.0**. Each topic has one authoritative
document. Where an existing guide already covers a topic in depth, this
index points to the right section instead of repeating it.

| # | Document | For | Where |
|---|---|---|---|
| 1 | Installation guide | Developers, evaluators | [INSTALLATION.md](INSTALLATION.md) |
| 2 | Administrator guide | Helpdesk administrators | [ADMINISTRATOR_GUIDE.md](ADMINISTRATOR_GUIDE.md) |
| 3 | User guide | Requesters | [USER_GUIDE.md](USER_GUIDE.md) |
| 3a | Technician workflow guide | Technicians | [TECHNICIAN_GUIDE.md](TECHNICIAN_GUIDE.md) |
| 4 | Production deployment guide | System administrators | [PRODUCTION_OPERATIONS.md](PRODUCTION_OPERATIONS.md), sections 1–6 and 10 |
| 4a | Staging runbook (exact commands for Ubuntu 24.04, tested on a disposable VM) | System administrators | [STAGING_RUNBOOK.md](STAGING_RUNBOOK.md) |
| 4b | Deployment handoff (decisions, infrastructure, real-server acceptance) | System administrators, sponsor | [DEPLOYMENT_HANDOFF.md](DEPLOYMENT_HANDOFF.md) |
| 4c | Configuration reference (every setting) | System administrators, developers | [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) |
| 5 | Backup and restoration guide | System administrators | [BACKUP_AND_RESTORE.md](BACKUP_AND_RESTORE.md) (procedures), with the design in [PRODUCTION_OPERATIONS.md §7](PRODUCTION_OPERATIONS.md#7-sqlite-backup-and-recovery) |
| 6 | Security configuration | System administrators, reviewers | [SECURITY_CONFIGURATION.md](SECURITY_CONFIGURATION.md) |
| 7 | Notification configuration | System administrators | [NOTIFICATIONS.md](NOTIFICATIONS.md) |
| 8 | Monitoring and troubleshooting | System administrators | [TROUBLESHOOTING.md](TROUBLESHOOTING.md), [PRODUCTION_OPERATIONS.md §9 Monitoring](PRODUCTION_OPERATIONS.md#9-monitoring) |
| 9 | Disaster recovery plan | System administrators, sponsor | [DISASTER_RECOVERY.md](DISASTER_RECOVERY.md) |
| 10 | Known limitations | Everyone | [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) |
| 11 | User acceptance testing checklist | Pilot administrator, sponsor | [UAT_CHECKLIST.md](UAT_CHECKLIST.md) |
| 11a | Staging acceptance record for rc2 (final acceptance checklist with evidence) | Sponsor, reviewers | [STAGING_ACCEPTANCE_1.0.0-rc2.md](STAGING_ACCEPTANCE_1.0.0-rc2.md) |
| 12 | Release notes and changelog | Everyone | [RELEASE_NOTES_1.0.1.md](RELEASE_NOTES_1.0.1.md), [CHANGELOG.md](../CHANGELOG.md) (earlier: [1.0.0](RELEASE_NOTES_1.0.0.md), [rc2](RELEASE_NOTES_1.0.0-rc2.md), [rc1](RELEASE_NOTES_1.0.0-rc1.md)) |
| 13 | Release checklist and deployment-readiness report | Owner, sponsor, reviewers | [RELEASE_CHECKLIST_1.0.0.md](RELEASE_CHECKLIST_1.0.0.md), [DEPLOYMENT_READINESS_1.0.0.md](DEPLOYMENT_READINESS_1.0.0.md) (earlier: [rc1 readiness](RELEASE_READINESS_1.0.0-rc1.md), [rc2 staging acceptance](STAGING_ACCEPTANCE_1.0.0-rc2.md)) |
| 14 | Release rehearsals (how to repeat the backup, production, reliability and mutation checks) | Developers, reviewers | [REHEARSALS.md](REHEARSALS.md) |
| 15 | Public demo mode (how it works, safety rules, local try-out) | Everyone, reviewers | [PUBLIC_DEMO.md](PUBLIC_DEMO.md) |
| 15a | Hosting the public demo (differences from the staging runbook, checks, operations) | System administrators | [DEMO_DEPLOYMENT.md](DEMO_DEPLOYMENT.md) |
| 16 | Contributing, security reports, code of conduct, third-party notices | Contributors | [CONTRIBUTING.md](../CONTRIBUTING.md), [SECURITY.md](../SECURITY.md), [CODE_OF_CONDUCT.md](../CODE_OF_CONDUCT.md), [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) |
| 17 | Project structure (where everything lives, where to make a change) and the VS Code workspace | Contributors, developers | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) |
| 18 | Project website (GitHub Pages): preview, checks, updates and publishing | Contributors, maintainers | [website/README.md](../website/README.md) |
| 19 | Developer reference (architecture, migrations, SLA definitions, security design, tests) | Developers, reviewers | [DEVELOPER_REFERENCE.md](DEVELOPER_REFERENCE.md) |

Other references:

* [AUDIT_RETENTION.md](AUDIT_RETENTION.md): archiving old audit events.
* [DEVELOPER_REFERENCE.md](DEVELOPER_REFERENCE.md): architecture, database
  schema and migrations, SLA definitions, the security design, the tests in
  each file, and the design history of each feature.

## What "verified" means in these documents

The documents state plainly whether something was **verified** (by
automated tests, the browser tests, or a rehearsal on disposable files)
or is a **requirement for the production environment** that has not been
carried out yet. No public deployment and no penetration test has taken
place.
