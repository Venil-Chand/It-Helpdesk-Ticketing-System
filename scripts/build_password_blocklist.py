"""
Build security_data/common_passwords.txt.gz from public password lists.

The application rejects any new password found in that file. The check is
entirely offline: submitted passwords are never sent anywhere.

Usage (from the project folder):

    python scripts/build_password_blocklist.py SOURCE.txt [SOURCE.txt ...] \
        [--long-only SOURCE.txt ...]

Each SOURCE contributes every entry from validation.MIN_PASSWORD_LENGTH to
validation.MAX_PASSWORD_LENGTH characters: shorter passwords are refused
by the length rule anyway. A source after --long-only contributes only
entries of at least LONG_ONLY_MIN_LENGTH characters. That keeps a very
large list's long entries without its millions of short ones, which would
make the blocklist too big to hold in every process's memory.

Entries are case-folded, de-duplicated, sorted and gzipped with a fixed
timestamp, so the same inputs always produce the same content (and, with
the same zlib version, a byte-identical file). Lines that are not valid
UTF-8 are skipped.

The sources used for the bundled file, the exact command and the SHA-256
checksums are listed in security_data/README.md. Rebuild the file whenever
the minimum length is lowered.
"""

import gzip
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import validation  # noqa: E402

OUTPUT = PROJECT_ROOT / "security_data" / "common_passwords.txt.gz"

# Shortest entry a --long-only source contributes: the minimum password
# length before it was lowered to 8, so those sources cover what they did
LONG_ONLY_MIN_LENGTH = 16

LONG_ONLY_FLAG = "--long-only"


def read_entries(path, min_length, max_length):
    entries = set()

    with open(path, "rb") as source:
        for raw in source:
            try:
                text = raw.decode("utf-8").rstrip("\r\n")
            except UnicodeDecodeError:
                continue

            if min_length <= len(text) <= max_length and "\n" not in text:
                entries.add(validation.normalize_for_blocklist(text))

    return entries


def build(sources, output=OUTPUT, long_only_sources=()):
    entries = set()

    for source in sources:
        entries |= read_entries(
            source,
            validation.MIN_PASSWORD_LENGTH,
            validation.MAX_PASSWORD_LENGTH
        )

    for source in long_only_sources:
        entries |= read_entries(
            source,
            max(LONG_ONLY_MIN_LENGTH, validation.MIN_PASSWORD_LENGTH),
            validation.MAX_PASSWORD_LENGTH
        )

    data = "".join(f"{entry}\n" for entry in sorted(entries)).encode()

    output.parent.mkdir(exist_ok=True)

    with open(output, "wb") as raw, gzip.GzipFile(
        filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9
    ) as compressed:
        compressed.write(data)

    return len(entries)


def split_arguments(argv):
    """(sources, long_only_sources); at least one full source is needed."""

    if LONG_ONLY_FLAG in argv:
        position = argv.index(LONG_ONLY_FLAG)
        sources, long_only = argv[:position], argv[position + 1:]
    else:
        sources, long_only = list(argv), []

    if not sources:
        sys.exit(__doc__)

    return sources, long_only


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)

    sources, long_only = split_arguments(sys.argv[1:])
    count = build(sources, long_only_sources=long_only)
    print(f"Wrote {count} entries to {OUTPUT}")
