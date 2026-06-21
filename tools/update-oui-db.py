#!/usr/bin/env python3
"""Regenerate LinSSID's vendor database (oui.datc) from the official IEEE registries.

LinSSID resolves a BSSID's manufacturer locally via /usr/share/linssid/oui.datc
(binary search in VendorDb.cpp). The file shipped with the project is several years
old, so newer IEEE assignments (e.g. AVM's 2C:91:AB block) are not recognised.

This script downloads the three IEEE MAC address registries and rewrites oui.datc
in the existing format, so VendorDb stays unchanged.

Usage:
    python3 tools/update-oui-db.py                 # download and write linssid-app/assets/oui.datc
    python3 tools/update-oui-db.py -o /tmp/oui.datc
    python3 tools/update-oui-db.py --mal oui.csv --mam mam.csv --mas oui36.csv   # use local CSVs

oui.datc format (one entry per line, sorted ascending by ID):
    header:  "<entry-count> <max-line-length>"
    line:    "<9 hex digits, UPPERCASE><type char L|M|S><organization name>"
The IEEE 'Assignment' field (6/7/9 hex for MA-L/MA-M/MA-S) is right-padded with
'0' to 9 digits; the type char drives the lookup mask in VendorDb.
"""

import argparse
import csv
import io
import os
import sys
import urllib.request

# IEEE registry -> (default download URL, oui.datc type char)
REGISTRIES = {
    "MA-L": ("https://standards-oui.ieee.org/oui/oui.csv", "L"),
    "MA-M": ("https://standards-oui.ieee.org/oui28/mam.csv", "M"),
    "MA-S": ("https://standards-oui.ieee.org/oui36/oui36.csv", "S"),
}

# A real browser-ish User-Agent; the IEEE server rejects some default agents.
USER_AGENT = "Mozilla/5.0 (LinSSID oui.datc updater)"

# Rewrite outdated organization names to their current name. Keys must match the
# IEEE "Organization Name" exactly (after whitespace is collapsed). Only the two
# AVM variants are mapped here; unrelated firms like "AvMap srlu" are left alone.
NAME_OVERRIDES = {
    "AVM GmbH": "FRITZ! GmbH",
    "AVM Audiovisuelles Marketing und Computersysteme GmbH": "FRITZ! GmbH",
}

DEFAULT_OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "linssid-app", "assets", "oui.datc"
)


def fetch(url):
    """Return the text content of a URL (raises on failure)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")


def load_csv_text(registry, local_path):
    if local_path:
        with open(local_path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    url = REGISTRIES[registry][0]
    print(f"  downloading {registry} from {url} ...", file=sys.stderr)
    return fetch(url)


def parse_registry(registry, text):
    """Yield (id9, typechar, name) tuples from one IEEE CSV.

    IEEE CSV columns: Registry, Assignment, Organization Name, Organization Address.
    """
    typechar = REGISTRIES[registry][1]
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)  # skip column header
    count = 0
    for row in reader:
        if len(row) < 3:
            continue
        assignment = row[1].strip().upper()
        name = row[2].strip()
        if not assignment or not name:  # skip private/empty assignments
            continue
        # one entry per line: collapse any internal whitespace/newlines
        name = " ".join(name.split())
        name = NAME_OVERRIDES.get(name, name)  # rewrite outdated names (e.g. AVM -> FRITZ!)
        id9 = assignment.ljust(9, "0")
        if len(id9) != 9:  # unexpected assignment width, skip defensively
            continue
        yield (id9, typechar, name)
        count += 1
    print(f"  {registry}: {count} entries", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="Regenerate oui.datc from IEEE registries.")
    ap.add_argument("-o", "--out", default=DEFAULT_OUT,
                    help="output oui.datc path (default: linssid-app/assets/oui.datc)")
    ap.add_argument("--mal", help="local MA-L (oui.csv) instead of downloading")
    ap.add_argument("--mam", help="local MA-M (mam.csv) instead of downloading")
    ap.add_argument("--mas", help="local MA-S (oui36.csv) instead of downloading")
    args = ap.parse_args()

    local = {"MA-L": args.mal, "MA-M": args.mam, "MA-S": args.mas}

    entries = []
    print("Building oui.datc ...", file=sys.stderr)
    try:
        for registry in ("MA-L", "MA-M", "MA-S"):
            text = load_csv_text(registry, local[registry])
            entries.extend(parse_registry(registry, text))
    except urllib.error.URLError as e:
        sys.exit(f"Download failed ({e}). Provide local CSVs via --mal/--mam/--mas, "
                 f"or run again with network access.")

    if not entries:
        sys.exit("No entries parsed; aborting (output left untouched).")

    # sort ascending by the 9-digit uppercase hex ID (C-locale == numeric order)
    entries.sort(key=lambda e: e[0])

    lines = [f"{id9}{typ}{name}" for (id9, typ, name) in entries]
    max_len = max(len(line) for line in lines)

    out_path = os.path.abspath(args.out)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(f"{len(lines)} {max_len}\n")
        fh.write("\n".join(lines))
        fh.write("\n")

    # self-check
    ids = {e[0] for e in entries}
    print(f"Wrote {len(lines)} entries to {out_path} (max line length {max_len}).",
          file=sys.stderr)
    for probe in ("2C91AB000", "00040E000"):
        print(f"  check {probe}: {'present' if probe in ids else 'MISSING'}", file=sys.stderr)


if __name__ == "__main__":
    main()
