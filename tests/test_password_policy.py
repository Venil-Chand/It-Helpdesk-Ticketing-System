"""
Password policy (Package 1b; minimum lowered from 16 to 8 characters).

The rules: at least 8 characters, at most 1,024, any characters including
spaces, typed twice, and not a common or breached password, the username
or a simple pattern. No character-class rules and no expiry. The blocklist
check is offline, and the list covers every length the policy accepts.

An 8-character minimum without multi-factor authentication is a
deliberate deviation from NIST SP 800-63B-4 (15 characters for
password-only authentication); see docs/SECURITY_CONFIGURATION.md.

All checks run against temporary databases; the real helpdesk.db is
never opened.
"""

import ast
import gzip
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import accounts
import setup_accounts
import validation

from account_helpers import (
    CHANGE_PASSWORD_URL,
    NEW_PASSWORD,
    PASSWORD,
    AccountTestCase,
)

PROJECT = Path(__file__).resolve().parent.parent

# Published in security_data/README.md; the bundled file must match them.
# The file checksum depends on the zlib version that compressed it; the
# content checksum (after decompressing) does not.
DOCUMENTED_BLOCKLIST_SHA256 = (
    "c9c36e385a321b80a80fe5747bfbabfb8a0cea1b18305b8fc5f686968abe3e2a"
)
DOCUMENTED_BLOCKLIST_CONTENT_SHA256 = (
    "8dcc3f8cfcfa63f4994d66198f659d858d43b91fbb768f30123b1c56fd67ab5a"
)

GOOD = "quiet-orbit-lantern-58"

# One character either side of the minimum, otherwise unremarkable: not in
# the blocklist, no username inside, no repeated or sequential pattern
SEVEN = "Vq4#tz8"
EIGHT = "Vq4#tz8m"
TOO_SHORT = "Password must contain at least 8 characters."

# Well-known breached passwords of 8 to 15 characters. Too short to matter
# under the old 16-character rule, so the list must now cover them.
COMMON_SHORT_PASSWORDS = (
    "password", "password1", "password123", "passw0rd", "iloveyou",
    "qwertyuiop", "sunshine", "princess", "football", "baseball",
    "trustno1", "welcome1",
)


def problem(password, username=None, confirmation=None):
    return validation.new_password_problem(
        password,
        password if confirmation is None else confirmation,
        username=username
    )


def a_blocked_password():
    """A real entry from the bundled list (the first, for determinism)."""

    return min(validation.load_blocklist())


# ---------------------------------------------------
# LENGTH AND CHARACTERS
# ---------------------------------------------------

class TestLengthRules(unittest.TestCase):

    def test_minimum_is_eight_characters(self):
        self.assertEqual(validation.MIN_PASSWORD_LENGTH, 8)
        self.assertEqual(problem(SEVEN), TOO_SHORT)            # 7
        self.assertIsNone(problem(EIGHT))                      # 8

    def test_lengths_the_old_sixteen_character_rule_refused(self):
        for password in ("Vq4#tz8mR", "mauve-kettle-71"):    # 9, 15
            with self.subTest(length=len(password)):
                self.assertIsNone(problem(password))

    def test_empty_password_is_refused(self):
        self.assertEqual(problem(""), TOO_SHORT)

    def test_at_least_sixty_four_characters_are_allowed(self):
        long_password = ("Tq8#vL2m!pW9zR4k" * 4)[:64]
        self.assertEqual(len(long_password), 64)
        self.assertIsNone(problem(long_password))

    def test_maximum_is_bounded_for_safe_hashing(self):
        self.assertEqual(validation.MAX_PASSWORD_LENGTH, 1024)

        # A pass phrase made of different words, so no pattern rule fires
        words = [f"word{n:04d}" for n in range(200)]
        at_limit = " ".join(words)[:1024]
        self.assertEqual(len(at_limit), 1024)
        self.assertIsNone(problem(at_limit))
        self.assertIsNotNone(problem(at_limit + "z"))

    def test_length_counts_characters_not_bytes(self):
        # 8 characters, 24 bytes in UTF-8: accepted
        cjk = "密码安全长句子心"
        self.assertEqual(len(cjk), 8)
        self.assertIsNone(problem(cjk))

        # 7 characters, 21 bytes: refused, although over 8 bytes
        self.assertEqual(len(cjk[:7].encode()), 21)
        self.assertEqual(problem(cjk[:7]), TOO_SHORT)

    def test_spaces_and_any_characters_are_accepted(self):
        for password in (
            "correct horse battery stapler",
            "émigré café naïve façade",
            "😀 sunlit harbour at dawn 🌊",
            "Tq8#vL2m!pW9zR4k~^[]{}",
        ):
            with self.subTest(password=password):
                self.assertIsNone(problem(password))

    def test_no_character_class_rules(self):
        # Lower-case letters only, no digit or symbol: acceptable
        self.assertIsNone(problem("plumquietharbourmeadow"))

    def test_confirmation_must_match(self):
        self.assertEqual(
            problem(GOOD, confirmation=GOOD + "!"), "Passwords do not match."
        )


# ---------------------------------------------------
# COMMON AND BREACHED PASSWORDS
# ---------------------------------------------------

class TestBlocklist(unittest.TestCase):

    def test_listed_password_is_refused(self):
        blocked = a_blocked_password()
        self.assertGreaterEqual(len(blocked), validation.MIN_PASSWORD_LENGTH)
        self.assertIn("common or breached", problem(blocked))

    def test_common_eight_to_fifteen_character_passwords_are_refused(self):
        # Refused by the list itself, not by some other rule
        for password in COMMON_SHORT_PASSWORDS:
            with self.subTest(password=password):
                self.assertIn("common or breached", problem(password) or "")
                self.assertIn("common or breached",
                              problem(password.upper()) or "")

    def test_list_was_built_for_the_current_minimum(self):
        # Rebuilt when the minimum was lowered: its shortest entries are
        # exactly as short as a password may be
        shortest = min(len(entry) for entry in validation.load_blocklist())
        self.assertEqual(shortest, validation.MIN_PASSWORD_LENGTH)

    def test_matching_ignores_letter_case(self):
        blocked = a_blocked_password()
        self.assertIsNotNone(problem(blocked.upper()))

    def test_well_known_breached_long_password_is_refused(self):
        # Long enough for the length rule, and in breach lists
        found = [
            candidate for candidate in (
                "passwordpassword", "1qaz2wsx3edc4rfv", "qwertyuiopasdfgh",
                "iloveyouiloveyou",
            )
            if validation.normalize_for_blocklist(candidate)
            in validation.load_blocklist()
        ]
        self.assertTrue(found)
        for password in found:
            with self.subTest(password=password):
                self.assertIsNotNone(problem(password))

    def test_bundled_file_matches_documented_checksum(self):
        data = validation.BLOCKLIST_PATH.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         DOCUMENTED_BLOCKLIST_SHA256)

    def test_bundled_content_matches_documented_checksum(self):
        data = gzip.decompress(validation.BLOCKLIST_PATH.read_bytes())
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         DOCUMENTED_BLOCKLIST_CONTENT_SHA256)

    def test_entries_are_normalised_and_within_the_length_limits(self):
        with gzip.open(validation.BLOCKLIST_PATH, "rt",
                       encoding="utf-8") as data:
            lines = data.read().split("\n")

        self.assertEqual(lines[-1], "")
        entries = lines[:-1]
        self.assertEqual(entries, sorted(set(entries)))
        self.assertGreater(len(entries), 50_000)

        for entry in entries:
            self.assertEqual(entry, validation.normalize_for_blocklist(entry))
            self.assertGreaterEqual(len(entry), validation.MIN_PASSWORD_LENGTH)
            self.assertLessEqual(len(entry), validation.MAX_PASSWORD_LENGTH)

    def test_missing_blocklist_fails_closed(self):
        # An installation without the file must not accept every password
        validation.load_blocklist.cache_clear()
        self.addCleanup(validation.load_blocklist.cache_clear)

        with patch.object(validation, "BLOCKLIST_PATH",
                          Path("/nonexistent/common_passwords.txt.gz")):
            with self.assertRaises(OSError):
                problem(GOOD)

    def test_check_is_offline(self):
        # validation.py must not be able to send a password anywhere
        tree = ast.parse((PROJECT / "validation.py").read_text())
        imported = {
            alias.name.split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for alias in (node.names if isinstance(node, ast.Import)
                          else [ast.alias(node.module or "")])
        }

        for module in ("socket", "urllib", "http", "requests", "ssl"):
            self.assertNotIn(module, imported)


class TestBlocklistBuilder(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "build_password_blocklist",
            PROJECT / "scripts" / "build_password_blocklist.py"
        )
        self.builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.builder)

    def test_build_is_deterministic_and_filters_entries(self):
        source = self.dir / "source.txt"
        source.write_bytes(
            b"short\n"
            b"LongEnoughPassword1\r\n"
            b"longenoughpassword1\n"
            b"\xff\xfe not utf-8 at all here\n"
            b"another-long-entry-xyz\n"
            + b"x" * 2000 + b"\n"
        )

        first, second = self.dir / "a.gz", self.dir / "b.gz"
        self.builder.build([source], output=first)
        self.builder.build([source], output=second)

        self.assertEqual(first.read_bytes(), second.read_bytes())

        with gzip.open(first, "rt", encoding="utf-8") as data:
            self.assertEqual(
                data.read(),
                "another-long-entry-xyz\nlongenoughpassword1\n"
            )

    def read(self, path):
        with gzip.open(path, "rt", encoding="utf-8") as data:
            return data.read()

    def test_entries_are_kept_down_to_the_minimum(self):
        source = self.dir / "source.txt"
        source.write_bytes(b"seven77\nEight888\nfifteen-chars15\n")
        output = self.dir / "out.gz"

        self.builder.build([source], output=output)

        # 7 characters dropped; 8 and 15 kept (and case-folded)
        self.assertEqual(self.read(output), "eight888\nfifteen-chars15\n")

    def test_long_only_sources_add_only_long_entries(self):
        # A very large list can be limited to the old 16-character band,
        # so its millions of short entries do not have to be held in memory
        full, large = self.dir / "full.txt", self.dir / "large.txt"
        full.write_bytes(b"shortish1\n")
        large.write_bytes(b"shortish2\nlong-enough-entry-16\n")
        output = self.dir / "out.gz"

        self.builder.build([full], output=output, long_only_sources=[large])

        self.assertEqual(self.builder.LONG_ONLY_MIN_LENGTH, 16)
        self.assertEqual(self.read(output),
                         "long-enough-entry-16\nshortish1\n")

    def test_command_line_separates_long_only_sources(self):
        self.assertEqual(
            self.builder.split_arguments(["a", "b", "--long-only", "c"]),
            (["a", "b"], ["c"])
        )
        self.assertEqual(self.builder.split_arguments(["a"]), (["a"], []))
        with self.assertRaises(SystemExit):
            self.builder.split_arguments(["--long-only", "c"])


# ---------------------------------------------------
# USERNAME AND PATTERNS
# ---------------------------------------------------

class TestUsernameAndPatterns(unittest.TestCase):

    def test_password_containing_the_username_is_refused(self):
        self.assertEqual(
            problem("hello-Margaret-2026!", username="margaret"),
            "Password must not contain the username."
        )

    def test_very_short_usernames_are_not_searched_for(self):
        # "bob" occurs in many ordinary words
        self.assertIsNone(problem("kebob-harbour-lantern", username="bob"))

    def test_repeated_blocks_are_refused(self):
        # Some of these are also in the breach list; refused either way
        for password in ("a" * 20, "ab" * 10, "xyz" * 6, "abcd" * 5):
            with self.subTest(password=password):
                self.assertIsNotNone(problem(password))

    def test_pattern_rule_catches_what_the_list_does_not(self):
        password = "Zq7%" * 5
        self.assertNotIn(validation.normalize_for_blocklist(password),
                         validation.load_blocklist())
        self.assertEqual(
            problem(password),
            "Password must not be a repeated or sequential pattern."
        )

    def test_sequences_are_refused(self):
        for password in ("abcdefghijklmnopq", "9876543210zyxwvu"[:10] * 2,
                         "qponmlkjihgfedcba"):
            with self.subTest(password=password):
                self.assertIsNotNone(problem(password))

    def test_longer_repeated_block_is_allowed(self):
        # Five characters repeated is beyond MAX_REPEATED_BLOCK
        self.assertIsNone(problem("tulip" * 4))


# ---------------------------------------------------
# EVERY WAY OF SETTING A PASSWORD USES THE POLICY
# ---------------------------------------------------

class TestPolicyIsAppliedEverywhere(AccountTestCase):

    def test_admin_cannot_create_account_with_blocked_password(self):
        blocked = a_blocked_password()
        response = self.signed_in("root").post("/admin/users/new", data={
            "username": "carol", "role": "user",
            "password": blocked, "confirm_password": blocked,
        })

        self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.account("carol"))
        self.assertNotIn(blocked, response.get_data(as_text=True))

    def test_admin_reset_refuses_password_with_username(self):
        with self.assertRaisesRegex(accounts.AccountError, "username"):
            accounts.reset_password(self.ids["root"], self.ids["alice"],
                                    "alice-spring-garden-2026")

        self.assertTrue(self.can_log_in("alice", PASSWORD))

    def test_own_change_refuses_blocked_password(self):
        blocked = a_blocked_password()
        client = self.signed_in("alice")

        response = client.post("/account/password", data={
            "current_password": PASSWORD,
            "new_password": blocked, "confirm_password": blocked,
        })

        self.assertEqual(response.status_code, 400)
        self.assertTrue(self.can_log_in("alice", PASSWORD))

    def test_setup_script_refuses_blocked_password(self):
        self.sql("DELETE FROM users")
        blocked = a_blocked_password()

        with patch("setup_accounts.getpass", return_value=blocked), \
                patch("builtins.print") as printed:
            setup_accounts.setup_account()

        self.assertEqual(self.sql("SELECT COUNT(*) FROM users"), [(0,)])
        self.assertIn("common or breached",
                      " ".join(str(c) for c in printed.call_args_list))

    def test_setup_script_refuses_a_common_short_password(self):
        self.sql("DELETE FROM users")

        with patch("setup_accounts.getpass", return_value="password123"), \
                patch("builtins.print") as printed:
            setup_accounts.setup_account()

        self.assertEqual(self.sql("SELECT COUNT(*) FROM users"), [(0,)])
        self.assertIn("common or breached",
                      " ".join(str(c) for c in printed.call_args_list))

    def test_policy_messages_never_echo_the_password(self):
        for password in (a_blocked_password(), "abcd" * 5,
                         "alice-spring-garden-2026"):
            with self.subTest(password=password):
                message = problem(password, username="alice") or ""
                self.assertNotIn(password, message)


# ---------------------------------------------------
# THE 8-CHARACTER MINIMUM IN EVERY WORKFLOW
# ---------------------------------------------------

class TestEightCharacterMinimumEverywhere(AccountTestCase):
    """
    Every way of setting a password refuses 7 characters, changing
    nothing, and accepts 8; the account can then sign in with it, so
    hashing and verification still work end to end.
    """

    def change_own(self, client, current, new):
        return client.post(CHANGE_PASSWORD_URL, data={
            "current_password": current,
            "new_password": new, "confirm_password": new,
        })

    def test_initial_administrator_from_setup_script(self):
        self.sql("DELETE FROM users")

        with patch("setup_accounts.getpass", return_value=SEVEN), \
                patch("builtins.print") as printed:
            setup_accounts.setup_account()

        self.assertEqual(self.sql("SELECT COUNT(*) FROM users"), [(0,)])
        self.assertIn(TOO_SHORT,
                      " ".join(str(c) for c in printed.call_args_list))

        with patch("setup_accounts.getpass", return_value=EIGHT), \
                patch("builtins.print"):
            setup_accounts.setup_account()

        self.assertEqual(self.sql("SELECT username, role FROM users"),
                         [("admin", "admin")])
        self.assertTrue(self.can_log_in("admin", EIGHT))

    def test_administrator_creates_an_account(self):
        root = self.signed_in("root")

        response = root.post("/admin/users/new", data={
            "username": "carol", "role": "user",
            "password": SEVEN, "confirm_password": SEVEN,
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn(TOO_SHORT, response.get_data(as_text=True))
        self.assertIsNone(self.account("carol"))

        root.post("/admin/users/new", data={
            "username": "carol", "role": "user",
            "password": EIGHT, "confirm_password": EIGHT,
        })
        self.assertIsNotNone(self.account("carol"))
        self.assertTrue(self.can_log_in("carol", EIGHT))

    def test_long_passwords_still_work(self):
        for username, password in (
            ("dave", ("Tq8#vL2m!pW9zR4k" * 4)[:64]),
            ("erin", " ".join(f"word{n:04d}" for n in range(200))[:1024]),
        ):
            with self.subTest(length=len(password)):
                accounts.create_account(self.ids["root"], username, "user",
                                        password)
                self.assertTrue(self.can_log_in(username, password))

    def test_administrator_resets_a_password(self):
        with self.assertRaisesRegex(accounts.AccountError, TOO_SHORT):
            accounts.reset_password(self.ids["root"], self.ids["bob"], SEVEN)
        self.assertTrue(self.can_log_in("bob", PASSWORD))

        accounts.reset_password(self.ids["root"], self.ids["bob"], EIGHT)
        self.assertTrue(self.can_log_in("bob", EIGHT))
        self.assertFalse(self.can_log_in("bob", PASSWORD))

        # Still audited, and the password itself never stored there
        self.assertEqual([row[2] for row in self.audit()], ["password_reset"])
        for row in self.sql("SELECT * FROM audit_events"):
            self.assertNotIn(EIGHT, " ".join(map(str, row)))

    def test_own_password_change(self):
        client = self.signed_in("alice")

        response = self.change_own(client, PASSWORD, SEVEN)
        self.assertEqual(response.status_code, 400)
        self.assertIn(TOO_SHORT, response.get_data(as_text=True))
        self.assertTrue(self.can_log_in("alice", PASSWORD))

        response = self.change_own(client, PASSWORD, EIGHT)
        self.assertNotEqual(response.status_code, 400)
        self.assertTrue(self.can_log_in("alice", EIGHT))
        self.assertFalse(self.can_log_in("alice", PASSWORD))

    def test_forced_first_login_change(self):
        accounts.reset_password(self.ids["root"], self.ids["bob"],
                                NEW_PASSWORD)
        client = self.must_change_password_on_login("bob", NEW_PASSWORD)

        response = self.change_own(client, NEW_PASSWORD, SEVEN)
        self.assertEqual(response.status_code, 400)
        self.must_change_password_on_login("bob", NEW_PASSWORD)

        self.change_own(client, NEW_PASSWORD, EIGHT)

        # The flag is cleared: signing in now lands on the dashboard
        self.signed_in("bob", EIGHT)

    def test_operator_recovery(self):
        with self.assertRaisesRegex(accounts.AccountError, TOO_SHORT):
            accounts.operator_reset_password("bob", SEVEN,
                                             operator="opsadmin")
        self.assertTrue(self.can_log_in("bob", PASSWORD))

        accounts.operator_reset_password("bob", EIGHT, operator="opsadmin")
        self.assertTrue(self.can_log_in("bob", EIGHT))

    def test_existing_accounts_keep_signing_in(self):
        # Passwords chosen under the old 16-character rule are unaffected
        for username in ("alice", "bob", "tech", "root"):
            with self.subTest(username=username):
                self.assertTrue(self.can_log_in(username, PASSWORD))

    def test_forms_show_the_eight_character_minimum(self):
        root = self.signed_in("root")
        pages = {
            "new account": root.get("/admin/users/new"),
            "account list (reset)": root.get("/admin/users"),
            "change password": self.signed_in("alice").get(
                CHANGE_PASSWORD_URL),
        }

        for label, response in pages.items():
            with self.subTest(label):
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn('minlength="8"', html)
                self.assertNotIn('minlength="16"', html)

        for label in ("new account", "change password"):
            with self.subTest(label):
                self.assertIn("At least 8 characters",
                              pages[label].get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
