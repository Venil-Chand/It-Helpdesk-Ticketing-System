"""
Check a running public demo from the outside, as a visitor would.

    python scripts/verify_public_demo.py https://demo.example.org
    python scripts/verify_public_demo.py http://127.0.0.1:5000 --local

Standard library only, so it runs from any computer with Python 3.10+.
It creates at most three private demo copies (one per role) and logs out
of each, which deletes them. Nothing else is changed on the server.
Add --rate-limit to also confirm that a 6th quick start is refused (this
uses up the address's start allowance for a minute).

--local skips the checks that need the real HTTPS front end (redirect
from http://, HSTS, a trusted certificate, Caddy hiding /readyz).

Prints one PASS/FAIL line per check and exits 1 if any check failed.
"""

import argparse
import http.cookiejar
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

TIMEOUT = 15
USER_AGENT = "helpdesk-demo-verifier/1.0"

ROLES = {
    "user": "jordan.lee",
    "technician": "sam.tech",
    "admin": "demo.admin",
}

# Paths that must never be served by a public demo
PRIVATE_PATHS = (
    "/.env", "/helpdesk.db", "/.git/config", "/app.py", "/requirements.lock",
    "/static/../app.py", "/instance/", "/backups/", "/etc/helpdesk/",
)

results = []


def check(name, passed, detail=""):
    results.append(passed)
    print(f"{'PASS' if passed else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail else ""))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# Certificates are checked against this computer's trusted authorities,
# or only the one given with --cafile (a test server with its own CA)
TLS_CONTEXT = ssl.create_default_context()


class Visitor:
    """One browser-like visitor with its own cookies."""

    def __init__(self, base):
        self.base = base.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar), NoRedirect(),
            urllib.request.HTTPSHandler(context=TLS_CONTEXT))
        self.opener.addheaders = [("User-Agent", USER_AGENT)]

    def request(self, path, data=None):
        url = self.base + path
        body = urllib.parse.urlencode(data).encode() if data is not None \
            else None
        request = urllib.request.Request(url, data=body)
        if data is not None:
            # Flask-WTF requires a same-origin Referer on HTTPS form posts
            request.add_header("Referer", self.base + "/login")
        try:
            response = self.opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        text = response.read().decode("utf-8", "replace")
        return response.status, response.headers, text

    def get(self, path):
        status, headers, text = self.request(path)
        # Follow same-site redirects by hand, keeping the cookies
        hops = 0
        while status in (301, 302, 303, 307, 308) and hops < 5:
            location = urllib.parse.urljoin(self.base + path,
                                            headers["Location"])
            path = location[len(self.base):] if location.startswith(
                self.base) else None
            if path is None:
                break
            status, headers, text = self.request(path)
            hops += 1
        return status, headers, text

    def csrf_token(self, path="/login"):
        _status, _headers, text = self.get(path)
        match = re.search(r'name="csrf_token"\s+value="([^"]+)"', text)
        return match.group(1) if match else None

    def post(self, path, data, token_from="/login"):
        token = self.csrf_token(token_from)
        status, headers, _text = self.request(
            path, {"csrf_token": token or "", **data})
        return status, headers

    def start(self, role):
        status, headers = self.post("/demo/start", {"role": role})
        return status, headers


def certificate_days_left(host, port=443):
    with socket.create_connection((host, port), timeout=TIMEOUT) as sock:
        with TLS_CONTEXT.wrap_socket(sock, server_hostname=host) as tls:
            expires = ssl.cert_time_to_seconds(tls.getpeercert()["notAfter"])
            return (expires - datetime.now(timezone.utc).timestamp()) / 86400, \
                tls.version()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("base_url")
    parser.add_argument("--local", action="store_true",
                        help="skip checks that need the HTTPS front end")
    parser.add_argument("--rate-limit", action="store_true",
                        help="also confirm a 6th quick start is refused")
    parser.add_argument("--cafile",
                        help="trust only this CA certificate (a test server)")
    parser.add_argument("--cert-min-days", type=float, default=7,
                        help="days the certificate must still be valid "
                             "(default 7; 0 for short-lived test certificates)")
    args = parser.parse_args()

    global TLS_CONTEXT
    if args.cafile:
        TLS_CONTEXT = ssl.create_default_context(cafile=args.cafile)

    base = args.base_url.rstrip("/")
    parts = urllib.parse.urlsplit(base)
    https = parts.scheme == "https"
    print(f"Verifying {base} at {datetime.now(timezone.utc):%Y-%m-%d %H:%M} "
          "UTC\n")

    # --- transport ---------------------------------------------------------
    if not args.local:
        check("uses https://", https)
        try:
            days, version = certificate_days_left(parts.hostname,
                                                  parts.port or 443)
            check("certificate is trusted by this computer and valid",
                  days > args.cert_min_days, f"{days:.1f} days left, {version}")
        except (OSError, ssl.SSLError) as error:
            check("certificate is trusted by this computer and valid", False,
                  type(error).__name__)

        plain = Visitor("http://" + parts.netloc)
        try:
            status, headers, _ = plain.request("/login")
            location = headers.get("Location", "")
            check("http:// redirects to https://",
                  status in (301, 302, 307, 308)
                  and location.startswith("https://" + parts.hostname),
                  f"{status} -> {location}")
        except OSError as error:
            check("http:// redirects to https://", False, type(error).__name__)

    visitor = Visitor(base)

    status, _headers, text = visitor.get("/healthz")
    check("/healthz answers 200", status == 200, f"{status} {text.strip()}")

    if not args.local:
        status, _headers, _ = visitor.get("/readyz")
        check("/readyz is not public (404 from the proxy)", status == 404,
              str(status))

    # --- the sign-in page and headers ----------------------------------------
    status, headers, text = visitor.get("/login")
    check("sign-in page loads", status == 200, str(status))
    check("sign-in page offers 'Explore the demo'",
          "Explore the demo" in text)
    check("sign-in page has no password field",
          'type="password"' not in text)

    expected = {
        "Content-Security-Policy": "default-src 'none'",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "same-origin",
        "Cache-Control": "no-store",
    }
    if https and not args.local:
        expected["Strict-Transport-Security"] = "max-age="

    for name, value in expected.items():
        check(f"header {name}", value in (headers.get(name) or ""),
              headers.get(name, "missing")[:60])

    if not args.local:
        check("no Server header", "Server" not in headers,
              headers.get("Server", ""))

    # --- private files ---------------------------------------------------------
    for path in PRIVATE_PATHS:
        status, _headers, text = visitor.request(path)
        check(f"{path} is not served", status in (400, 403, 404)
              and "SECRET_KEY" not in text and "SQLite format" not in text,
              str(status))

    # --- password sign-in is off ----------------------------------------------
    status, headers = visitor.post("/login", {"username": "demo.admin",
                                              "password": "guess-1234"})
    _s, _h, text = visitor.get("/")
    check("password sign-in is refused",
          "Password sign-in is turned off" in text
          and "demo.admin" not in text, str(status))

    # --- each role -------------------------------------------------------------
    for role, username in ROLES.items():
        person = Visitor(base)
        status, headers = person.start(role)
        check(f"[{role}] start creates a private copy",
              status == 302 and headers.get("Location", "").rstrip("/")
              in ("", base), f"{status} -> {headers.get('Location')}")

        cookie = headers.get("Set-Cookie", "")
        if https:
            check(f"[{role}] session cookie is Secure, HttpOnly, SameSite, "
                  "__Host-",
                  all(flag in cookie for flag in ("Secure", "HttpOnly",
                                                  "SameSite=Lax"))
                  and cookie.startswith("__Host-"), cookie.split(";")[0][:20]
                  + "...")

        status, _h, text = person.get("/")
        check(f"[{role}] dashboard shows {username} and the demo banner",
              status == 200 and username in text and "Public demo" in text,
              str(status))

        status, _h, text = person.get("/demo/inbox")
        check(f"[{role}] simulated inbox", status == 200
              and "[SIMULATED]" in text, str(status))

        status, _h, text = person.get("/admin/users")
        if role == "admin":
            check(f"[{role}] account list is visible and read-only",
                  status == 200 and "turned off in this public demo" in text,
                  str(status))
            person.post("/admin/users/new", {
                "username": "verifier-probe", "role": "admin",
                "password": "x" * 24, "confirm_password": "x" * 24,
            }, token_from="/admin/users/new")
            _s, _h, text = person.get("/admin/users")
            check(f"[{role}] creating an account is refused",
                  "verifier-probe" not in text)
        else:
            check(f"[{role}] account administration is forbidden",
                  status == 403, str(status))

        status, _h, text = person.get("/account/password")
        person.post("/account/password", {
            "current_password": "x", "new_password": "y" * 24,
            "confirm_password": "y" * 24}, token_from="/account/password")
        _s, _h, text = person.get("/account/password")
        check(f"[{role}] password change is refused",
              "cannot be changed in the public demo" in text)

        status, headers = person.post("/logout", {}, token_from="/")
        _s, _h, text = person.get("/login")
        check(f"[{role}] logout deletes the copy",
              "You have left the demo" in text, str(status))

    # --- rate limit ------------------------------------------------------------
    if args.rate_limit:
        probe = Visitor(base)
        statuses = [probe.start("user")[0] for _ in range(6)]
        check("6th quick start is refused (429)", statuses[-1] == 429,
              ",".join(map(str, statuses)))
        probe.post("/logout", {}, token_from="/")

    failed = results.count(False)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
