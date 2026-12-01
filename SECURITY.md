# Security policy

## Reporting a vulnerability

Please report security problems **privately**, not in a public issue:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability**. This uses GitHub's private vulnerability reporting.

Please include what you found, the steps to reproduce it, and the version or commit you tested. You will get an acknowledgement within 7 days. This is a one-person project, so a fix can take longer. You will be credited in the release notes unless you prefer otherwise.

Please do **not**:

- test against the public demo in ways that disrupt it for others: no load testing, denial of service or spam;
- try to access the server, its other services or its provider account;
- use social engineering against anyone.

Reading the code and running your own copy are always welcome: see [INSTALLATION.md](docs/INSTALLATION.md).

## Supported versions

| Version | Security fixes |
|---|---|
| 1.0.x (latest) | Yes |
| Release candidates (`1.0.0-rc*`) | No: upgrade to 1.0.x |

## What the project does and does not claim

- The security design is documented in [SECURITY_CONFIGURATION.md](docs/SECURITY_CONFIGURATION.md) and its limits in [KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md). Both are tested by an automated suite of more than 1,400 tests and by browser tests.
- The project has **not** had an independent security audit or penetration test, and it holds **no** compliance certification.
- The public demo ([PUBLIC_DEMO.md](docs/PUBLIC_DEMO.md)) contains only fictional data. Each visitor works in a private, disposable copy, and account administration is turned off there.
