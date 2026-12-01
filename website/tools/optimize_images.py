"""
Make the website's screenshot images from docs/screenshots/.

The website shows six of the eight README screenshots, converted to WebP
at the widths the page asks for (srcset). Run it again after the
screenshots in docs/screenshots/ change:

    uv run --with pillow python website/tools/optimize_images.py

or, in any virtual environment with Pillow installed:

    python website/tools/optimize_images.py

Pillow is needed only for this tool. It is not a dependency of the
helpdesk or of the website, which is plain static files.
"""

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs" / "screenshots"
TARGET = ROOT / "website" / "public" / "assets" / "img" / "screens"

# screenshot name -> widths to produce (the page's srcset lists the same)
SCREENS = {
    "technician-dashboard": (800, 1366),
    "ticket-detail": (800, 1366),
    "employee-dashboard": (800, 1366),
    "simulated-inbox": (800, 1366),
    "audit-log": (800, 1366),
    "phone-dashboard": (390,),
}

# Screenshots are mostly flat colour and text: a high WebP quality keeps
# small text sharp and still saves about half of the PNG size
QUALITY = 84


def convert(name, widths):
    source = SOURCE / f"{name}.png"
    with Image.open(source) as image:
        image = image.convert("RGB")
        written = []
        for width in widths:
            if width > image.width:
                raise SystemExit(f"{source}: narrower than {width}px")
            height = round(image.height * width / image.width)
            resized = (image if width == image.width
                       else image.resize((width, height), Image.LANCZOS))
            target = TARGET / f"{name}-{width}.webp"
            resized.save(target, "WEBP", quality=QUALITY, method=6)
            written.append((target, width, height))
    return written


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, widths in SCREENS.items():
        for target, width, height in convert(name, widths):
            size = target.stat().st_size
            total += size
            print(f"{target.relative_to(ROOT)}  {width}x{height}  "
                  f"{size // 1024} KiB")
    print(f"total {total // 1024} KiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
