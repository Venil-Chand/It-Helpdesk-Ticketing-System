"""
Every link, button and form field has a name assistive technology can read.

A link that contains only an icon (such as the "back" arrow) is announced
by a screen reader as just "link", and a text box with only a placeholder
has no label once the user starts typing. Each page is rendered through the
real routes and templates and its HTML is checked:

* <a href> and <button>: visible text, aria-label or title;
* every page: at least one heading (h1-h6), so screen-reader users can
  find the page's title and sections;
* <input> (not hidden/submit/button), <select>, <textarea>: a <label for>,
  an enclosing <label>, aria-label or aria-labelledby. A field hidden from
  everyone (aria-hidden="true", hidden, Bootstrap's d-none) needs none.

The real helpdesk.db is never opened.
"""

import os
import re
import tempfile
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import database as db
from app import app
from tests.auth_helpers import sign_in

FIELD_TAGS = {"input", "select", "textarea"}
UNLABELLED_INPUT_TYPES = {"hidden", "submit", "button", "reset", "image"}


class _Audit(HTMLParser):
    """Collects controls without an accessible name."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.label_for = set()
        self.label_depth = 0
        self.fields = []          # (description, id, inside_label, named)
        self.open_named = []      # stack of [description, has_name, text]
        self.headings = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings += 1
        if tag == "label":
            self.label_depth += 1
            if attrs.get("for"):
                self.label_for.add(attrs["for"])
        if tag in ("a", "button") and (tag == "button" or "href" in attrs):
            named = bool(attrs.get("aria-label") or attrs.get("title")
                         or attrs.get("aria-labelledby"))
            self.open_named.append([f"<{tag} {attrs}>", named, ""])
        if tag in FIELD_TAGS:
            if tag == "input" and attrs.get("type", "text") in \
                    UNLABELLED_INPUT_TYPES:
                return
            # Hidden from everyone, assistive technology included
            if attrs.get("aria-hidden") == "true" or "hidden" in attrs or \
                    "d-none" in (attrs.get("class") or "").split():
                return
            named = bool(attrs.get("aria-label")
                         or attrs.get("aria-labelledby"))
            self.fields.append((f"<{tag} name={attrs.get('name')!r}>",
                                attrs.get("id"), self.label_depth > 0, named))

    def handle_endtag(self, tag):
        if tag == "label":
            self.label_depth -= 1
        if tag in ("a", "button") and self.open_named and \
                self.open_named[-1][0].startswith(f"<{tag} "):
            description, named, text = self.open_named.pop()
            if not (named or text.strip()):
                self.problems_found.append(f"no name: {description}")

    def handle_data(self, data):
        for entry in self.open_named:
            entry[2] += data

    def problems(self, html):
        self.problems_found = []
        self.feed(html)
        self.close()
        for description, field_id, inside_label, named in self.fields:
            if not (named or inside_label or
                    (field_id and field_id in self.label_for)):
                self.problems_found.append(f"no label: {description}")
        if not self.headings:
            self.problems_found.append("no heading on the page")
        return self.problems_found


def accessibility_problems(html):
    return _Audit().problems(html)


def accessibility_problems_in(fragment):
    return accessibility_problems("<h1>Page</h1>" + fragment)


class TestAuditHelper(unittest.TestCase):
    """The checker itself finds what it should and nothing else."""

    def test_page_without_heading_is_reported(self):
        self.assertEqual(accessibility_problems("<p>Text</p>"),
                         ["no heading on the page"])

    def test_icon_only_link_is_reported(self):
        self.assertTrue(accessibility_problems_in(
            '<a href="/"><i class="bi bi-arrow-left"></i></a>'))

    def test_icon_link_with_aria_label_passes(self):
        self.assertEqual(accessibility_problems_in(
            '<a href="/" aria-label="Back"><i class="bi"></i></a>'), [])

    def test_link_with_text_passes(self):
        self.assertEqual(accessibility_problems_in(
            '<a href="/"><i class="bi"></i> Back</a>'), [])

    def test_placeholder_only_textarea_is_reported(self):
        self.assertTrue(accessibility_problems_in(
            '<textarea name="content" placeholder="Write"></textarea>'))

    def test_field_hidden_from_everyone_passes(self):
        self.assertEqual(accessibility_problems_in(
            '<input name="username" class="d-none" aria-hidden="true">'), [])

    def test_labelled_fields_pass(self):
        self.assertEqual(accessibility_problems_in(
            '<label for="t">Note</label><textarea id="t" name="c"></textarea>'
            '<label>Role <select name="r"></select></label>'
            '<input type="hidden" name="csrf_token">'
            '<input name="q" aria-label="Search">'), [])


class TestPagesHaveAccessibleNames(unittest.TestCase):

    def setUp(self):
        self.old_testing = app.config["TESTING"]
        self.old_csrf = app.config.get("WTF_CSRF_ENABLED")
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()

        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        db_patch = patch.object(
            db, "DB_PATH", os.path.join(temp_dir.name, "a11y.db"))
        db_patch.start()
        self.addCleanup(db_patch.stop)
        db.init_db()

        conn = db.get_db()
        for username, role in [("admin", "admin"), ("tech1", "technician"),
                               ("alice", "user")]:
            conn.execute(
                "INSERT INTO users (username, password_hash, role) "
                "VALUES (?, ?, ?)",
                (username, generate_password_hash("unused-test-value"), role))
        conn.commit()
        conn.close()

        # One ticket with a comment, so the ticket page shows every section
        sign_in(self, self.client, "alice", "user")
        response = self.client.post("/tickets/new", data={
            "title": "Printer offline", "description": "Paper jam",
            "priority": "High"})
        self.ticket_id = int(re.search(r"/tickets/(\d+)",
                                       response.headers["Location"]).group(1))
        self.client.post(f"/tickets/{self.ticket_id}/comment",
                         data={"content": "Still broken"})

    def tearDown(self):
        app.config["TESTING"] = self.old_testing
        if self.old_csrf is None:
            app.config.pop("WTF_CSRF_ENABLED", None)
        else:
            app.config["WTF_CSRF_ENABLED"] = self.old_csrf

    def assert_page_ok(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        self.assertEqual(
            accessibility_problems(response.get_data(as_text=True)), [], path)

    def test_signed_out_pages(self):
        self.client.post("/logout")
        with self.client.session_transaction() as session:
            session.clear()
        self.assert_page_ok("/login")

    def test_requester_pages(self):
        sign_in(self, self.client, "alice", "user")
        for path in ("/", "/tickets/new", f"/tickets/{self.ticket_id}",
                     "/account/password"):
            with self.subTest(path=path):
                self.assert_page_ok(path)

    def test_staff_ticket_page(self):
        sign_in(self, self.client, "tech1", "technician")
        self.assert_page_ok(f"/tickets/{self.ticket_id}")

    def test_administrator_pages(self):
        sign_in(self, self.client, "admin", "admin")
        for path in ("/", f"/tickets/{self.ticket_id}", "/admin/users",
                     "/admin/users/new", "/admin/audit"):
            with self.subTest(path=path):
                self.assert_page_ok(path)


if __name__ == "__main__":
    unittest.main()
