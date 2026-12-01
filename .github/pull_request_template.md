## What and why

<!-- The problem this solves and how. Link the issue, if any. -->

## How it was tested

<!-- Commands run and their results. New behaviour needs a test that fails without the change. -->

## Checklist

- [ ] Tests added or updated, and all CI checks pass
- [ ] Every route still checks role and ownership on the server; every form has CSRF protection
- [ ] No inline scripts or styles (the Content-Security-Policy forbids them)
- [ ] No secrets, `.env`, databases, backups or real personal data in the change, the logs or the screenshots
- [ ] Documentation and `CHANGELOG.md` (*Unreleased*) updated
- [ ] Database change? A new numbered migration with tests
