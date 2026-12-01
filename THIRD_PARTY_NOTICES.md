# Third-party notices

The IT Helpdesk's own code is licensed under the MIT License (see [LICENSE](LICENSE)). It uses the third-party work below, each under its own license.

## Included in this repository

### SecLists (password blocklist data)

`security_data/common_passwords.txt.gz` is derived from password lists in [SecLists](https://github.com/danielmiessler/SecLists), commit `e6b76a2dcacb52442672399a549f44947548b30d`, folder `Passwords/Common-Credentials/`. The derivation is described in [security_data/README.md](security_data/README.md).

SecLists is licensed under the MIT License:

> Copyright (c) 2018 Daniel Miessler
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Loaded by visitors' browsers (not included)

- [Bootstrap](https://getbootstrap.com/) 5.3.2 and [Bootstrap Icons](https://icons.getbootstrap.com/) 1.11.3. Both are MIT licensed, © The Bootstrap Authors, and are loaded from cdnjs with Subresource Integrity hashes.

## Installed from PyPI (not included)

`requirements.lock` pins these packages. pip downloads them; they are not copied into this repository. Their licenses, as checked with `pip-licenses` on 2026-12-01:

| Package | License |
|---|---|
| Flask, Werkzeug, Jinja2, MarkupSafe, itsdangerous, click, python-dotenv, pycparser | BSD-3-Clause |
| Flask-WTF, WTForms | BSD |
| wrapt | BSD-2-Clause |
| cryptography | Apache-2.0 OR BSD-3-Clause |
| packaging | Apache-2.0 OR BSD-2-Clause |
| Flask-Limiter, limits, redis, gunicorn, Deprecated, blinker, ordered-set | MIT |
| cffi | MIT-0 |

All of them are permissive licenses, compatible with this project's MIT License.
