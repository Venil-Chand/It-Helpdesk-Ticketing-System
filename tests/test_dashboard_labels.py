"""
Regression tests for the dashboard's ticket-list heading and filter labels.

Found in the 1.0.0-rc2 browser review:
  * a standard user's list was headed "All Tickets", although it only ever
    shows that user's own tickets;
  * the status and priority filters both read just "All", so the two
    controls could not be told apart.

The filter VALUES are unchanged ("All" still means no filter), so existing
links and bookmarks keep working; only the visible text changed.
The database functions are mocked and DB_PATH points at a folder that
does not exist, as in tests/test_search_route.py.
"""

import os
import re
import tempfile
import unittest
from unittest.mock import patch

import database as db
from app import app
from tests.auth_helpers import sign_in


class TestDashboardLabels(unittest.TestCase):

    def setUp(self):
        self.old_testing = app.config["TESTING"]
        self.old_csrf = app.config.get("WTF_CSRF_ENABLED")
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()

        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        for target in (
            patch.object(db, "DB_PATH", os.path.join(temp_dir.name, "missing", "helpdesk.db")),
            patch("app.db.get_sla_stats", return_value=dict.fromkeys(db.SLA_STATUS_LABELS, 0)),
            patch("app.db.count_tickets", return_value=0),
            patch("app.db.get_tickets_page", return_value=[]),
            patch("app.db.get_stats", return_value={
                "total": 0, "open": 0, "in_progress": 0, "critical": 0}),
        ):
            target.start()
            self.addCleanup(target.stop)

    def tearDown(self):
        app.config["TESTING"] = self.old_testing
        if self.old_csrf is None:
            app.config.pop("WTF_CSRF_ENABLED", None)
        else:
            app.config["WTF_CSRF_ENABLED"] = self.old_csrf

    def dashboard(self, username, role, query=""):
        sign_in(self, self.client, username, role)
        response = self.client.get("/" + query)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    @staticmethod
    def heading(html):
        match = re.search(r'bi-list-ul[^>]*></i>\s*([^<]+?)\s*</h5>', html)
        return match.group(1) if match else None

    @staticmethod
    def options(html, select_id):
        select = re.search(rf'<select\s+id="{select_id}".*?</select>', html, re.S).group(0)
        return [(value, " ".join(text.split()))
                for value, text in re.findall(r'<option\s+value="([^"]*)"[^>]*>(.*?)</option>',
                                              select, re.S)]

    # ---- heading -----------------------------------------------------------

    def test_standard_user_sees_my_tickets(self):
        self.assertEqual(self.heading(self.dashboard("alice", "user")), "My Tickets")

    def test_technician_sees_all_tickets(self):
        self.assertEqual(self.heading(self.dashboard("tom", "technician")), "All Tickets")

    def test_administrator_sees_all_tickets(self):
        self.assertEqual(self.heading(self.dashboard("ada", "admin")), "All Tickets")

    # ---- filter labels -----------------------------------------------------

    def test_status_filter_names_its_all_option(self):
        status = self.options(self.dashboard("alice", "user"), "status-filter")
        self.assertEqual(status[0], ("All", "All statuses"))
        self.assertIn(("Open", "Open"), status)

    def test_priority_filter_names_its_all_option(self):
        priority = self.options(self.dashboard("alice", "user"), "priority-filter")
        self.assertEqual(priority[0], ("All", "All priorities"))
        self.assertIn(("High", "High"), priority)

    def test_sla_filter_names_its_all_option(self):
        sla = self.options(self.dashboard("alice", "user"), "sla-filter")
        self.assertEqual(sla[0], ("", "All SLA statuses"))

    def test_the_three_all_options_can_be_told_apart(self):
        html = self.dashboard("alice", "user")
        labels = [self.options(html, s)[0][1]
                  for s in ("status-filter", "priority-filter", "sla-filter")]
        self.assertEqual(len(set(labels)), 3, labels)

    def test_selected_filter_is_still_marked_selected(self):
        html = self.dashboard("alice", "user", "?status=Open&priority=All")
        status = re.search(r'<select\s+id="status-filter".*?</select>', html, re.S).group(0)
        self.assertRegex(status, r'value="Open"\s+selected')
        priority = re.search(r'<select\s+id="priority-filter".*?</select>', html, re.S).group(0)
        self.assertRegex(priority, r'value="All"\s+selected')


if __name__ == "__main__":
    unittest.main()
