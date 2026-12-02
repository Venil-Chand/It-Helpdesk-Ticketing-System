# Contributing

Thank you for your interest. Bug reports, documentation fixes and small, focused improvements are welcome.

## Before you start

- **Security problems**: report them privately, as described in [SECURITY.md](SECURITY.md), not in an issue.
- **Larger changes**: open an issue first and describe the problem, so we can agree on an approach before you spend time on it.
- Read [KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md): some limits are deliberate.

## Set up

Linux or WSL2 with Python 3.13:

```bash
git clone https://github.com/Venil-Chand/it-helpdesk-ticketing-system.git
cd it-helpdesk-ticketing-system
python3 -m venv .venv && source .venv/bin/activate
pip install --require-hashes -r requirements.lock
export SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

[PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) explains where everything lives and where to make a change. If you use VS Code, the repository's `.vscode/` folder selects the interpreter and provides the tasks, tests and debug configurations: see [Working in Visual Studio Code](docs/PROJECT_STRUCTURE.md#working-in-visual-studio-code).

To run the application, see the quick start in the [README](README.md#quick-local-demonstration). To try the public-demo mode locally, see [PUBLIC_DEMO.md](docs/PUBLIC_DEMO.md#try-it-on-your-own-computer).

## Run the checks CI runs

```bash
python -m unittest discover -s tests                   # unit and integration tests
python -m unittest discover -s rehearsals/tests -t .   # rehearsal harness

# Browser tests (Chromium through Playwright)
pip install -r e2e/requirements.txt
python -m playwright install --with-deps --only-shell chromium
python -m unittest discover -s e2e
```

Redis-backed rate-limit tests run when `HELPDESK_TEST_REDIS_URL` points at a disposable Redis database (CI uses `redis://127.0.0.1:6379/15`). Otherwise they are skipped. Dependency changes must keep `requirements.lock` hash-pinned and must pass `pip-audit`: see the *Dependency lock* section of [STAGING_RUNBOOK.md](docs/STAGING_RUNBOOK.md).

Changes to the project website in `website/` have their own checks and preview: see [website/README.md](website/README.md).

## Pull requests

- One topic per pull request, on a branch from `main`.
- Add or update tests for every behaviour change. A fix comes with a test that fails without it.
- Keep the security rules: every route checks the role and ownership on the server, every form has CSRF protection, there are no inline scripts or styles (the CSP forbids them), and no secret is ever logged, printed or committed.
- Update the documentation that describes the behaviour, and `CHANGELOG.md` under *Unreleased*.
- Never commit `.env`, databases, backups, keys or real personal data. Test data uses reserved names such as `example.com` and `example.invalid`.
- All CI checks must pass. The maintainer reviews and merges.

## Style

- Follow the existing code: plain Python and Flask, small functions, comments that explain *why*.
- Write user-facing text in plain English.
- Database changes are numbered migrations in `migrations.py`, applied in a single transaction, with tests in `tests/test_migrations.py`.

By contributing, you agree that your contributions are licensed under the project's license (see [LICENSE](LICENSE)).
