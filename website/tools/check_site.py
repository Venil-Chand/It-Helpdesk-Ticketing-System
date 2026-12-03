"""
Check website/public before it is published to GitHub Pages.

    python3 website/tools/check_site.py                  # website/public
    python3 website/tools/check_site.py path/to/folder
    python3 website/tools/check_site.py --list-external  # also print links
    python3 website/tools/check_site.py --repository-name it-helpdesk-ticketing-system

Everything in the folder is published, so the check fails (exit status 1)
on anything that should not be public or that would be broken:

* Path: GitHub Pages serves the site under the repository's exact name,
  and the path is case-sensitive. With --repository-name (the workflow
  passes it), the check fails unless the site's path is /<name>/.

* Files: only static website file types; no hidden files, source code,
  databases, archives, keys or environment files; every file is used by a
  page; size limits.
* Content: no secrets or private keys, no paths from a developer's
  computer, no email addresses except the reserved example.com/.org/.net,
  and no IP addresses except loopback and the documentation ranges.
* Pages: language, title, description, viewport and Content Security
  Policy; one h1 and no skipped heading levels; unique ids; images with
  alt text and dimensions; buttons with a type; no inline scripts, styles
  or event handlers (the CSP would block them), no target="_blank".
* Links: every relative link, image, stylesheet, script and #anchor
  resolves inside the folder; external links use https and an approved
  host; only 404.html uses root-relative paths, under the site's path.
* Versions: every stylesheet and script link ends in ?v= and the first
  10 hex digits of the file's SHA-256, so a browser never shows a new page
  with an old cached stylesheet or script. Run
  website/tools/stamp_assets.py after changing one.
* Scripts: no network requests, eval, or HTML injection.
* Images: the social card is a 1200 x 630 PNG.

Only the Python standard library is used.
"""

import argparse
import hashlib
import json
import re
import struct
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

# The repository's exact name, case included: GitHub Pages paths are
# case-sensitive, so a different spelling is a different, missing address
BASE_PATH = "/it-helpdesk-ticketing-system/"
SITE_HOST = "venil-chand.github.io"
DEFAULT_FOLDER = Path(__file__).resolve().parents[1] / "public"

# Stylesheets and scripts are linked as file?v=<version>. GitHub Pages lets
# browsers cache files for 10 minutes; a new version means a new address,
# so a fresh page can never be drawn with an old stylesheet or script.
VERSIONED_SUFFIXES = (".css", ".js")


def asset_version(path):
    """The first 10 hex digits of the file's SHA-256."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:10]

ALLOWED_EXTENSIONS = {
    ".html", ".css", ".js", ".svg", ".png", ".webp", ".jpg", ".jpeg",
    ".woff2", ".txt",
}
TEXT_EXTENSIONS = {".html", ".css", ".js", ".svg", ".txt"}
ALLOWED_HOSTS = {"github.com", SITE_HOST}
# Files a page does not link to but that must still be published
UNREFERENCED_OK = {"404.html"}

MAX_FILE_BYTES = 400 * 1024
MAX_TOTAL_BYTES = 2560 * 1024

SECRET_PATTERNS = [
    ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("a GitHub token", re.compile(
        r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("an AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("a Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("an API key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}")),
    ("a Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("a secret value", re.compile(
        r"(?i)\b(?:secret_key|api_key|apikey|password|passwd|token|"
        r"smtp_password|redis_password)\s*[=:]\s*['\"]?[^\s'\"<>]{8,}")),
]
PRIVATE_PATH = re.compile(
    r"(?i)/home/[a-z_][a-z0-9_-]*/|/Users/[A-Za-z]|[A-Z]:\\Users\\|"
    r"\\\\wsl|wsl\.localhost|/mnt/[a-z]/|/etc/helpdesk/credentials")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net"}
IPV4 = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?!\.?\d)")
ALLOWED_IP_PREFIXES = ("127.", "192.0.2.", "198.51.100.", "203.0.113.")
SVG_GEOMETRY = re.compile(r'\s(?:d|points|viewBox|transform)="[^"\n]*"')

SCRIPT_FORBIDDEN = [
    ("a network request", re.compile(
        r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|\bWebSocket\b|\bEventSource\b|\bimport\s*\(")),
    ("eval", re.compile(r"\beval\s*\(|\bnew\s+Function\s*\(")),
    ("HTML injection", re.compile(
        r"\.(?:inner|outer)HTML\b|insertAdjacentHTML|document\.write")),
    ("a web address", re.compile(r"https?://")),
]

CSS_URL = re.compile(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)")


class Page(HTMLParser):
    """Collects what the checks need from one HTML file."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self.in_title = False
        self.meta = {}
        self.csp = None
        self.ids = []
        self.headings = []
        self.urls = []          # (attribute, url)
        self.problems = []
        self.inline_scripts = []
        self.in_script = None
        self.script_text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        line = self.getpos()[0]
        where = f"line {line}"

        if tag == "html":
            self.lang = a.get("lang")
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            if a.get("http-equiv", "").lower() == "content-security-policy":
                self.csp = a.get("content", "")
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
                if key in ("og:image", "og:url", "twitter:image"):
                    self.urls.append((key, a.get("content", ""), line))
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append((int(tag[1]), line))
        if "id" in a:
            self.ids.append(a["id"])
        for name, value in attrs:
            if name.startswith("on"):
                self.problems.append(f"{where}: inline event handler {name}=")
            if name == "style":
                self.problems.append(f"{where}: inline style= (blocked by the CSP)")
        if a.get("target") == "_blank":
            self.problems.append(f"{where}: target=_blank")
        if tag == "style":
            self.problems.append(f"{where}: <style> element (blocked by the CSP)")
        if tag == "img":
            if "alt" not in a:
                self.problems.append(f"{where}: image without alt text")
            if not (a.get("width") and a.get("height")):
                self.problems.append(f"{where}: image without width and height")
        if tag == "button" and "type" not in a:
            self.problems.append(f"{where}: button without a type")
        if tag == "script":
            if a.get("src"):
                self.urls.append(("src", a["src"], line))
            else:
                self.in_script = (a.get("type", ""), line)
                self.script_text = []
        for name in ("href", "src"):
            if name in a and not (tag == "script" and name == "src"):
                self.urls.append((name, a[name], line))
        if "srcset" in a:
            for candidate in a["srcset"].split(","):
                part = candidate.strip().split()
                if part:
                    self.urls.append(("srcset", part[0], line))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_script is not None:
            kind, line = self.in_script
            self.inline_scripts.append((kind, "".join(self.script_text), line))
            self.in_script = None

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_script is not None:
            self.script_text.append(data)


def png_size(path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


class Checker:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.problems = []
        self.referenced = set()
        self.external = set()
        self.pages = {}
        self.stats = {"files": 0, "bytes": 0, "links": 0}

    def problem(self, path, message):
        name = path.relative_to(self.folder).as_posix() if isinstance(path, Path) else path
        self.problems.append(f"{name}: {message}")

    # ---------- files ----------

    def files(self):
        return sorted(p for p in self.folder.rglob("*") if p.is_file() or p.is_symlink())

    def check_files(self):
        for path in self.files():
            rel = path.relative_to(self.folder)
            self.stats["files"] += 1
            if path.is_symlink():
                self.problem(path, "symbolic link")
                continue
            if any(part.startswith(".") for part in rel.parts):
                self.problem(path, "hidden file or folder")
            if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                self.problem(path, f"file type {path.suffix or '(none)'} is not published")
            size = path.stat().st_size
            self.stats["bytes"] += size
            if size > MAX_FILE_BYTES:
                self.problem(path, f"{size // 1024} KiB is over the "
                                   f"{MAX_FILE_BYTES // 1024} KiB limit")
        if self.stats["bytes"] > MAX_TOTAL_BYTES:
            self.problem("(folder)", f"{self.stats['bytes'] // 1024} KiB in total is over "
                                     f"the {MAX_TOTAL_BYTES // 1024} KiB limit")

    # ---------- content ----------

    def check_text(self, path, text):
        for label, pattern in SECRET_PATTERNS:
            match = pattern.search(text)
            if match:
                self.problem(path, f"looks like {label} (line {line_of(text, match.start())})")
        match = PRIVATE_PATH.search(text)
        if match:
            self.problem(path, f"private path {match.group(0)!r} "
                               f"(line {line_of(text, match.start())})")
        for match in EMAIL.finditer(text):
            domain = match.group(0).rsplit("@", 1)[1].lower()
            if domain not in ALLOWED_EMAIL_DOMAINS:
                self.problem(path, f"email address (line {line_of(text, match.start())}); "
                                   "use example.com")
        # SVG geometry ("M2.9.8.1...") is numbers, not addresses
        geometry_free = SVG_GEOMETRY.sub(lambda m: " " * len(m.group(0)), text)
        for match in IPV4.finditer(geometry_free):
            parts = [int(p) for p in match.groups()]
            if any(p > 255 for p in parts):
                continue
            if not match.group(0).startswith(ALLOWED_IP_PREFIXES):
                self.problem(path, f"IP address {match.group(0)} (line "
                                   f"{line_of(text, match.start())}); use a documentation range")

    def check_contents(self):
        for path in self.files():
            if path.suffix.lower() not in TEXT_EXTENSIONS or path.is_symlink():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                self.problem(path, "not valid UTF-8")
                continue
            self.check_text(path, text)
            if path.suffix == ".html":
                self.check_page(path, text)
            elif path.suffix == ".css":
                self.check_css(path, text)
            elif path.suffix == ".js":
                self.check_script(path, text)

    # ---------- pages ----------

    def check_page(self, path, text):
        page = Page()
        page.feed(text)
        page.close()
        self.pages[path] = page
        for message in page.problems:
            self.problem(path, message)
        if not page.lang:
            self.problem(path, "<html> has no lang")
        if not page.title.strip():
            self.problem(path, "no <title>")
        if "viewport" not in page.meta:
            self.problem(path, "no viewport meta tag")
        if path.name != "404.html" and not page.meta.get("description"):
            self.problem(path, "no meta description")
        if page.csp is None:
            self.problem(path, "no Content-Security-Policy meta tag")
        elif "default-src 'none'" not in page.csp or "'unsafe-inline'" in page.csp:
            self.problem(path, "Content-Security-Policy must start from default-src 'none' "
                               "and must not allow 'unsafe-inline'")
        levels = [level for level, _ in page.headings]
        if levels.count(1) != 1:
            self.problem(path, f"{levels.count(1)} h1 headings (expected 1)")
        previous = 0
        for level, line in page.headings:
            if level > previous + 1:
                self.problem(path, f"line {line}: h{level} skips a level after h{previous}")
            previous = level
        seen = set()
        for element_id in page.ids:
            if element_id in seen:
                self.problem(path, f"duplicate id {element_id!r}")
            seen.add(element_id)
        for kind, body, line in page.inline_scripts:
            if kind != "application/ld+json":
                self.problem(path, f"line {line}: inline script (blocked by the CSP)")
                continue
            try:
                json.loads(body)
            except ValueError as error:
                self.problem(path, f"line {line}: structured data is not valid JSON ({error})")

    def check_links(self):
        for path, page in self.pages.items():
            for attribute, url, line in page.urls:
                self.stats["links"] += 1
                self.check_url(path, url, line, page)

    def check_url(self, path, url, line, page):
        where = f"line {line}: {url!r}"
        if not url:
            self.problem(path, f"line {line}: empty link")
            return
        parts = urlsplit(url)
        if parts.scheme in ("mailto", "tel", "data", "javascript", "file", "http"):
            self.problem(path, f"{where}: {parts.scheme}: links are not allowed")
            return
        if parts.scheme == "https":
            host = parts.hostname or ""
            if host not in ALLOWED_HOSTS:
                self.problem(path, f"{where}: host {host!r} is not approved")
                return
            self.external.add(url)
            if host == SITE_HOST:
                if not parts.path.startswith(BASE_PATH):
                    self.problem(path, f"{where}: not under {BASE_PATH}")
                    return
                self.resolve(path, unquote(parts.path[len(BASE_PATH):]), parts.fragment, where,
                             parts.query)
            return
        if parts.scheme or url.startswith("//"):
            self.problem(path, f"{where}: unsupported link")
            return
        if url.startswith("#"):
            if parts.fragment and parts.fragment not in page.ids:
                self.problem(path, f"{where}: no element with this id")
            return
        if url.startswith("/"):
            if path.name != "404.html":
                self.problem(path, f"{where}: root-relative link breaks under {BASE_PATH}; "
                                   "use a relative link")
                return
            if not parts.path.startswith(BASE_PATH):
                self.problem(path, f"{where}: not under {BASE_PATH}")
                return
            self.resolve(path, unquote(parts.path[len(BASE_PATH):]), parts.fragment, where,
                         parts.query)
            return
        relative = (path.parent / unquote(parts.path)).resolve()
        try:
            inside = relative.relative_to(self.folder).as_posix()
        except ValueError:
            self.problem(path, f"{where}: points outside the published folder")
            return
        self.resolve(path, inside, parts.fragment, where, parts.query)

    def resolve(self, path, inside, fragment, where, query=""):
        target = self.folder / inside if inside else self.folder
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            self.problem(path, f"{where}: file not found")
            return
        self.referenced.add(target.resolve())
        if target.suffix in VERSIONED_SUFFIXES:
            expected = f"v={asset_version(target)}"
            if query != expected:
                self.problem(path, f"{where}: needs ?{expected} so browsers never mix a new "
                                   "page with an old cached file (run website/tools/stamp_assets.py)")
        if fragment and target.suffix == ".html":
            page = self.pages.get(target) or self.load(target)
            if page is not None and fragment not in page.ids:
                self.problem(path, f"{where}: no element with id {fragment!r}")

    def load(self, target):
        page = Page()
        page.feed(target.read_text(encoding="utf-8"))
        return page

    # ---------- stylesheets and scripts ----------

    def check_css(self, path, text):
        if "@import" in text:
            self.problem(path, "@import is not allowed")
        for match in CSS_URL.finditer(text):
            url = match.group(2)
            if url.startswith(("data:", "http:", "https:", "//")):
                self.problem(path, f"url({url}) is not allowed; use a local file")
                continue
            target = (path.parent / unquote(url.split("#")[0].split("?")[0])).resolve()
            if not target.is_file():
                self.problem(path, f"url({url}): file not found")
            else:
                self.referenced.add(target)

    def check_script(self, path, text):
        for label, pattern in SCRIPT_FORBIDDEN:
            match = pattern.search(text)
            if match:
                self.problem(path, f"contains {label} (line {line_of(text, match.start())})")

    # ---------- images and use ----------

    def check_images(self):
        card = self.folder / "assets" / "img" / "social-card.png"
        if not card.is_file():
            self.problem("assets/img/social-card.png", "missing")
        elif png_size(card) != (1200, 630):
            self.problem(card, f"is {png_size(card)}, expected a 1200 x 630 PNG")
        icon = self.folder / "assets" / "img" / "apple-touch-icon.png"
        if icon.is_file() and png_size(icon) != (180, 180):
            self.problem(icon, f"is {png_size(icon)}, expected a 180 x 180 PNG")

    def check_use(self):
        for path in self.files():
            if path.name in UNREFERENCED_OK and path.parent == self.folder:
                continue
            if path.resolve() not in self.referenced:
                self.problem(path, "not used by any page; remove it so it is not published")

    def run(self):
        if not (self.folder / "index.html").is_file():
            self.problem("(folder)", "no index.html")
            return self.problems
        self.check_files()
        self.check_contents()
        self.check_links()
        self.check_images()
        self.check_use()
        return self.problems


def line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def check(folder):
    """Return (problems, checker) for a folder."""

    checker = Checker(folder)
    return checker.run(), checker


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the website before it is published.")
    parser.add_argument("folder", nargs="?", default=str(DEFAULT_FOLDER))
    parser.add_argument("--list-external", action="store_true",
                        help="print every external link (to check them online)")
    parser.add_argument("--repository-name",
                        help="fail unless the site's path is /NAME/ (GitHub Pages paths "
                             "follow the repository's exact name, case included)")
    args = parser.parse_args(argv)
    problems, checker = check(args.folder)
    if args.repository_name is not None and f"/{args.repository_name}/" != BASE_PATH:
        problems.append(f"the site's path {BASE_PATH} does not match the repository name "
                        f"{args.repository_name!r}: GitHub Pages serves the site under "
                        f"/{args.repository_name}/ (update BASE_PATH, the page's own "
                        f"addresses, 404.html and preview.py)")
    if args.list_external:
        for url in sorted(checker.external):
            print(url)
    print(f"Checked {checker.stats['files']} files "
          f"({checker.stats['bytes'] // 1024} KiB), {len(checker.pages)} pages, "
          f"{checker.stats['links']} links ({len(checker.external)} external).")
    if problems:
        print(f"{len(problems)} problem(s):")
        for message in problems:
            print(f"  {message}")
        return 1
    print("No problems found: the folder is safe to publish.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
