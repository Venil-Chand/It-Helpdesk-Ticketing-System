"""
Tests for check_site.py: the published folder passes, and every kind of
problem it must catch is caught when planted in a copy of the folder.

    python -m unittest discover -s website/tools -p "test_check_site.py" -v

Only the Python standard library is used.
"""

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_site  # noqa: E402
import preview  # noqa: E402
import stamp_assets  # noqa: E402

PUBLIC = Path(__file__).resolve().parents[1] / "public"


class CheckSiteTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name) / "public"
        shutil.copytree(PUBLIC, self.folder)

    def tearDown(self):
        self.tmp.cleanup()

    def problems(self):
        problems, _ = check_site.check(self.folder)
        return problems

    def assert_caught(self, fragment):
        problems = self.problems()
        self.assertTrue(any(fragment in p for p in problems),
                        f"expected a problem mentioning {fragment!r}, got {problems}")

    def edit_index(self, old, new):
        index = self.folder / "index.html"
        text = index.read_text(encoding="utf-8")
        self.assertIn(old, text)
        index.write_text(text.replace(old, new, 1), encoding="utf-8")

    def test_the_published_folder_passes(self):
        self.assertEqual(check_site.check(PUBLIC)[0], [])

    # ---------- the site's path ----------

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            status = check_site.main([*args, str(PUBLIC)])
        return status, output.getvalue()

    def test_the_path_matching_the_repository_name_passes(self):
        name = check_site.BASE_PATH.strip("/")
        self.assertEqual(self.run_main("--repository-name", name)[0], 0)

    def test_a_path_in_the_wrong_case_is_refused(self):
        name = check_site.BASE_PATH.strip("/").swapcase()
        self.assertNotEqual(f"/{name}/", check_site.BASE_PATH)
        status, output = self.run_main("--repository-name", name)
        self.assertEqual(status, 1)
        self.assertIn("does not match the repository name", output)

    def test_the_preview_serves_the_same_path(self):
        self.assertEqual(preview.BASE, check_site.BASE_PATH)

    # ---------- files that must never be published ----------

    def test_a_database_is_refused(self):
        (self.folder / "helpdesk.db").write_bytes(b"SQLite format 3\x00")
        self.assert_caught("helpdesk.db: file type .db is not published")

    def test_an_environment_file_is_refused(self):
        (self.folder / ".env").write_text("SECRET_KEY=x\n")
        self.assert_caught(".env: hidden file or folder")

    def test_application_source_is_refused(self):
        (self.folder / "app.py").write_text("print('hi')\n")
        self.assert_caught("app.py: file type .py is not published")

    def test_an_archive_is_refused(self):
        (self.folder / "backup.tar.gz").write_bytes(b"\x1f\x8b")
        self.assert_caught("backup.tar.gz: file type .gz is not published")

    def test_an_unused_file_is_refused(self):
        (self.folder / "assets" / "img" / "extra.png").write_bytes(
            (self.folder / "assets" / "img" / "apple-touch-icon.png").read_bytes())
        self.assert_caught("extra.png: not used by any page")

    def test_an_oversized_file_is_refused(self):
        big = self.folder / "assets" / "img" / "social-card.png"
        big.write_bytes(big.read_bytes() + b"\x00" * (500 * 1024))
        self.assert_caught("over the 400 KiB limit")

    # ---------- content ----------

    def test_a_secret_is_refused(self):
        # Built at run time, so secret scanners do not flag this test file
        fake = "SECRET" + "_KEY=" + "0123456789abcdef" * 2
        (self.folder / "assets" / "fonts" / "LICENSE-atkinson-hyperlegible-mono.txt").write_text(
            fake + "\n")
        self.assert_caught("looks like a secret value")

    def test_a_private_key_is_refused(self):
        self.edit_index("</footer>", "</footer><!-- -----BEGIN OPENSSH PRIVATE KEY----- -->")
        self.assert_caught("looks like a private key")

    def test_a_real_email_address_is_refused(self):
        self.edit_index("© 2026 Venil Chand.", "© 2026 Venil Chand, someone@gmail.com.")
        self.assert_caught("email address")

    def test_an_example_email_address_is_allowed(self):
        self.edit_index("© 2026 Venil Chand.", "© 2026 Venil Chand, jordan.lee@example.com.")
        self.assertEqual(self.problems(), [])

    def test_a_real_ip_address_is_refused(self):
        self.edit_index("© 2026 Venil Chand.", "© 2026 Venil Chand, 8.8.8.8.")
        self.assert_caught("IP address 8.8.8.8")

    def test_a_private_path_is_refused(self):
        self.edit_index("© 2026 Venil Chand.", "© 2026 Venil Chand, /home/someone/.env")
        self.assert_caught("private path")

    # ---------- pages ----------

    def test_an_inline_script_is_refused(self):
        self.edit_index("</body>", "<script>alert(1)</script></body>")
        self.assert_caught("inline script")

    def test_an_inline_style_is_refused(self):
        self.edit_index('<p class="lede">', '<p class="lede" style="color:red">')
        self.assert_caught("inline style=")

    def test_an_event_handler_is_refused(self):
        self.edit_index('<p class="lede">', '<p class="lede" onclick="x()">')
        self.assert_caught("inline event handler")

    def test_an_image_without_alt_text_is_refused(self):
        self.edit_index('alt="The technician dashboard', 'data-alt="The technician dashboard')
        self.assert_caught("image without alt text")

    def test_a_second_h1_is_refused(self):
        self.edit_index('<h2 id="features-title">', '<h1>Extra</h1><h2 id="features-title">')
        self.assert_caught("2 h1 headings")

    def test_a_skipped_heading_level_is_refused(self):
        self.edit_index('<h3 id="sla-title">', '<h5>Deep</h5><h3 id="sla-title">')
        self.assert_caught("h5 skips a level")

    def test_a_missing_csp_is_refused(self):
        self.edit_index('http-equiv="Content-Security-Policy"', 'http-equiv="X-Nothing"')
        self.assert_caught("no Content-Security-Policy")

    # ---------- links ----------

    def test_a_broken_relative_link_is_refused(self):
        self.edit_index('href="assets/css/site.css?', 'href="assets/css/missing.css?')
        self.assert_caught("file not found")

    def test_a_broken_anchor_is_refused(self):
        self.edit_index('href="#features"', 'href="#no-such-section"')
        self.assert_caught("no element with this id")

    def test_a_link_outside_the_folder_is_refused(self):
        self.edit_index('href="assets/css/site.css?', 'href="../../README.md?')
        self.assert_caught("points outside the published folder")

    def test_a_root_relative_link_is_refused(self):
        self.edit_index('href="assets/css/site.css?', 'href="/assets/css/site.css?')
        self.assert_caught("root-relative link")

    # ---------- versions of stylesheets and scripts ----------

    def test_a_stylesheet_link_without_its_version_is_refused(self):
        index = self.folder / "index.html"
        index.write_text(re.sub(r'(assets/css/site\.css)\?v=[0-9a-f]+', r"\1",
                                index.read_text(encoding="utf-8")), encoding="utf-8")
        self.assert_caught("needs ?v=")

    def test_a_changed_script_with_the_old_version_is_refused(self):
        script = self.folder / "assets" / "js" / "theme.js"
        script.write_text(script.read_text() + "\n// changed\n")
        problems = [p for p in self.problems() if "needs ?v=" in p]
        # theme.js is linked from both pages, so both must be restamped
        self.assertEqual(len(problems), 2, problems)

    def test_stamping_brings_every_version_up_to_date(self):
        for name in ("css/site.css", "js/site.js", "js/theme.js"):
            asset = self.folder / "assets" / name
            asset.write_text(asset.read_text() + "\n/* changed */\n")
        self.assertTrue(any("needs ?v=" in p for p in self.problems()))
        self.assertEqual(sorted(stamp_assets.stamp(self.folder)), ["404.html", "index.html"])
        self.assertEqual(self.problems(), [])
        self.assertEqual(stamp_assets.stamp(self.folder), [])

    def test_the_published_pages_are_stamped(self):
        copy = Path(self.tmp.name) / "copy"
        shutil.copytree(PUBLIC, copy)
        self.assertEqual(stamp_assets.stamp(copy), [], "run website/tools/stamp_assets.py")

    def test_plain_http_is_refused(self):
        self.edit_index('href="https://github.com/Venil-Chand/it-helpdesk-ticketing-system"',
                        'href="http://github.com/Venil-Chand/it-helpdesk-ticketing-system"')
        self.assert_caught("http: links are not allowed")

    def test_an_unapproved_host_is_refused(self):
        self.edit_index('href="https://github.com/Venil-Chand/it-helpdesk-ticketing-system"',
                        'href="https://example.net/tracker"')
        self.assert_caught("is not approved")

    def test_a_share_image_that_does_not_exist_is_refused(self):
        self.edit_index("assets/img/social-card.png\">", "assets/img/missing.png\">")
        self.assert_caught("file not found")

    # ---------- scripts and stylesheets ----------

    def test_a_network_request_in_a_script_is_refused(self):
        script = self.folder / "assets" / "js" / "site.js"
        script.write_text(script.read_text() + "\nfetch('/x');\n")
        self.assert_caught("contains a network request")

    def test_html_injection_in_a_script_is_refused(self):
        script = self.folder / "assets" / "js" / "showcase.js"
        script.write_text(script.read_text() + "\ndocument.body.innerHTML = 'x';\n")
        self.assert_caught("contains HTML injection")

    def test_a_remote_font_in_the_stylesheet_is_refused(self):
        css = self.folder / "assets" / "css" / "site.css"
        remote = '@font-face { src: url("https://fonts.example.com/x.woff2"); }'
        css.write_text(css.read_text() + "\n" + remote + "\n")
        self.assert_caught("is not allowed; use a local file")


if __name__ == "__main__":
    unittest.main()
