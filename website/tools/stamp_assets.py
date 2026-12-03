"""
Stamp the stylesheet and script links in the website's pages with each
file's version, so browsers fetch the new file as soon as it changes.

    python3 website/tools/stamp_assets.py                 # website/public
    python3 website/tools/stamp_assets.py path/to/folder

GitHub Pages lets browsers cache files for 10 minutes. Without a version
in the address, a visitor can get the new page with the old stylesheet,
and the layout breaks until the cache expires. Each link becomes
file.css?v=<first 10 hex digits of the file's SHA-256>; check_site.py
refuses a link whose version does not match the file. Run this after
changing any .css or .js file. Only the Python standard library is used.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_site import BASE_PATH, DEFAULT_FOLDER, VERSIONED_SUFFIXES, asset_version  # noqa: E402

LINK = re.compile(r'\b(href|src)="([^"?#]+\.(?:css|js))(?:\?v=[^"#]*)?"')


def stamp(folder):
    """Rewrite every page's stylesheet and script links; return the pages changed."""
    folder = Path(folder).resolve()
    changed = []
    for page in sorted(folder.rglob("*.html")):
        text = page.read_text(encoding="utf-8")

        def versioned(match):
            attribute, url = match.group(1), match.group(2)
            if url.startswith(BASE_PATH):
                target = folder / url[len(BASE_PATH):]
            elif url.startswith(("/", "http:", "https:")):
                return match.group(0)
            else:
                target = page.parent / url
            if target.suffix not in VERSIONED_SUFFIXES or not target.is_file():
                return match.group(0)
            return f'{attribute}="{url}?v={asset_version(target)}"'

        new = LINK.sub(versioned, text)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed.append(page.relative_to(folder).as_posix())
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description="Stamp stylesheet and script links with their versions.")
    parser.add_argument("folder", nargs="?", default=str(DEFAULT_FOLDER))
    args = parser.parse_args(argv)
    changed = stamp(args.folder)
    print("Updated: " + ", ".join(changed) if changed else "All versions were already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
