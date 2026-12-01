"""
Browser tests for the public demonstration mode (helpdesk/demo.py).

A disposable helpdesk (harness.HelpdeskServer) runs with
HELPDESK_DEMO_MODE=1 and a demo folder inside its temporary directory.
No administrator is created: in demo mode nobody signs in with a password,
visitors choose a role under "Explore the demo" instead.

Like test_browser_workflows.py, every page is checked for
Content-Security-Policy violations and JavaScript errors.

Run (from the repository root):

    python -m unittest discover -s e2e -p "test_public_demo_browser.py" -v
"""

import re
import unittest

from playwright.sync_api import expect, sync_playwright

from harness import HelpdeskServer

expect.set_options(timeout=10_000)

ROLE_BUTTONS = {
    "user": "Explore as Employee",
    "technician": "Explore as Technician",
    "admin": "Explore as Administrator",
}


class PublicDemoBrowserTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

        cls.server = HelpdeskServer()
        cls.addClassCleanup(cls.server.close)
        cls.demo_dir = cls.server.dir / "demo-sandboxes"
        cls.server.env.update({
            "HELPDESK_DEMO_MODE": "1",
            "HELPDESK_DEMO_DIR": str(cls.demo_dir),
            "HELPDESK_DEMO_TTL_MINUTES": "30",
        })
        result = cls.server.flask("init-db")
        assert "version 10" in result.stdout, result.stdout + result.stderr

    def setUp(self):
        # A fresh web process empties the per-address rate-limit counters
        self.server.stop_web()
        self.server.start_web()
        self.page_problems = []
        self.contexts = []

    def tearDown(self):
        for context in self.contexts:
            context.close()
        self.assertEqual(self.page_problems, [],
                         "CSP violations or JavaScript errors in the browser")

    def new_page(self, **options):
        context = self.browser.new_context(base_url=self.server.url,
                                           **options)
        self.contexts.append(context)
        page = context.new_page()

        def on_console(message):
            if message.type == "error" and \
                    "Failed to load resource" not in message.text:
                self.page_problems.append(message.text)

        page.on("console", on_console)
        page.on("pageerror",
                lambda error: self.page_problems.append(str(error)))
        return page

    def submit(self, page, button):
        with page.expect_navigation():
            button.click()

    def explore(self, page, role):
        page.goto("/login")
        self.submit(page, page.get_by_role("button",
                                           name=re.compile(ROLE_BUTTONS[role])))
        expect(page.get_by_text("Public demo")).to_be_visible()

    def sandboxes(self):
        return sorted(self.demo_dir.glob("*.sqlite3"))

    # --- tests -----------------------------------------------------------

    def test_sign_in_page_offers_the_three_roles_and_no_password(self):
        page = self.new_page()
        page.goto("/login")

        expect(page.get_by_role("heading", name="Explore the demo")) \
            .to_be_visible()
        for label in ROLE_BUTTONS.values():
            expect(page.get_by_role("button", name=re.compile(label))) \
                .to_be_visible()
        expect(page.locator("input[type=password]")).to_have_count(0)

    def test_employee_raises_a_ticket_and_sees_the_simulated_email(self):
        page = self.new_page()
        self.explore(page, "user")

        expect(page.locator("nav")).to_contain_text("jordan.lee")
        expect(page.get_by_text("VPN disconnects every 20 minutes")) \
            .to_be_visible()
        # Other people's tickets stay hidden from an employee
        expect(page.get_by_text("Level 2 printer shows as offline")) \
            .to_have_count(0)

        page.goto("/tickets/new")
        page.fill("#title", "Headset microphone not working")
        page.fill("#description", "Nobody can hear me in Teams calls.")
        page.check("#p_High")
        self.submit(page, page.locator("form[action='/tickets/new'] "
                                       "button[type=submit]"))
        expect(page.get_by_text("created successfully")).to_be_visible()
        ticket_id = re.search(r"/tickets/(\d+)", page.url).group(1)

        page.goto("/demo/inbox")
        expect(page.get_by_text(f"Ticket #{ticket_id} created").first) \
            .to_be_visible()
        expect(page.get_by_text("[SIMULATED]").first).to_be_visible()

    def test_technician_works_a_ticket(self):
        page = self.new_page()
        self.explore(page, "technician")

        page.get_by_text("Level 2 printer shows as offline").click()
        page.wait_for_url(re.compile(r"/tickets/\d+$"))

        page.select_option("#status", "In Progress")
        page.select_option("#assigned_to", "sam.tech")
        self.submit(page, page.locator("form[action$='/update'] "
                                       "button[type=submit]"))
        expect(page.locator("#status")).to_have_value("In Progress")

        page.fill("#comment_content", "Replaced the network cable.")
        self.submit(page, page.locator("form[action$='/comment'] "
                                       "button[type=submit]"))
        expect(page.get_by_text("Replaced the network cable.")) \
            .to_be_visible()

    def test_administrator_can_look_but_not_change_accounts(self):
        page = self.new_page()
        self.explore(page, "admin")

        page.goto("/admin/users")
        expect(page.get_by_text("kim.contractor").first).to_be_visible()
        expect(page.get_by_text("Account changes are turned off in this "
                                "public demo")).to_be_visible()

        page.goto("/admin/users/new")
        page.fill("#username", "intruder")
        page.fill("#password", "a perfectly long pass phrase here")
        page.fill("#confirm_password", "a perfectly long pass phrase here")
        self.submit(page, page.locator("form[action='/admin/users/new'] "
                                       "button[type=submit]"))
        expect(page.get_by_text("Account changes are turned off in the "
                                "public demo")).to_be_visible()
        expect(page.get_by_text("intruder")).to_have_count(0)

        page.goto("/admin/audit")
        expect(page.get_by_text("Account deactivated").first) \
            .to_be_visible()

    def test_two_visitors_never_see_each_others_work(self):
        alice, bob = self.new_page(), self.new_page()
        self.explore(alice, "user")
        self.explore(bob, "user")

        alice.goto("/tickets/new")
        alice.fill("#title", "Alice's private ticket")
        alice.fill("#description", "Only Alice may see this.")
        self.submit(alice, alice.locator("form[action='/tickets/new'] "
                                         "button[type=submit]"))

        bob.goto("/")
        expect(bob.get_by_text("Alice's private ticket")).to_have_count(0)
        alice.goto("/")
        expect(alice.get_by_text("Alice's private ticket")).to_be_visible()

    def test_logging_out_deletes_the_private_copy(self):
        page = self.new_page()
        before = set(self.sandboxes())
        self.explore(page, "user")
        created = set(self.sandboxes()) - before
        self.assertEqual(len(created), 1)

        self.submit(page, page.locator("form[action='/logout'] button"))

        expect(page.get_by_text("You have left the demo")).to_be_visible()
        self.assertFalse(created.pop().exists())

    def test_keyboard_and_phone_width(self):
        page = self.new_page(viewport={"width": 375, "height": 740},
                             is_mobile=True, has_touch=True)
        page.goto("/login")

        # No sideways scrolling on a small phone
        self.assertLessEqual(
            page.evaluate("document.documentElement.scrollWidth"), 375)

        # The first role button is reachable and usable with the keyboard
        button = page.get_by_role("button",
                                  name=re.compile(ROLE_BUTTONS["user"]))
        button.focus()
        with page.expect_navigation():
            page.keyboard.press("Enter")
        expect(page.get_by_text("Public demo")).to_be_visible()
        self.assertLessEqual(
            page.evaluate("document.documentElement.scrollWidth"), 375)


if __name__ == "__main__":
    unittest.main()
