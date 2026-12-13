#!/usr/bin/env bash
# Fetch PUBLIC NHAI/MoRTH reference documents into data/public/ (gitignored).
# Reads data/public/MANIFEST.csv: downloads each row whose URL is a direct PDF,
# saves it as data/public/<name>.pdf, and verifies the SHA-256.
# Rows that are HTML shells or user-downloaded are skipped (see MANIFEST status).
# No sample content is ever fetched. Never overwrites an existing verified file.
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
DEST="$ROOT/data/public"
MANIFEST="$DEST/MANIFEST.csv"

if [[ ! -f "$MANIFEST" ]]; then
  echo "manifest missing: $MANIFEST" >&2
  exit 1
fi

mkdir -p "$DEST"
python3 - "$MANIFEST" "$DEST" <<'PY'
import csv, hashlib, os, sys, urllib.request
manifest, dest = sys.argv[1], sys.argv[2]
with open(manifest, newline="", encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh))
fetched = verified = skipped = failed = 0
for row in rows:
    name = (row.get("name") or "").strip()
    url = (row.get("url") or "").strip()
    sha = (row.get("sha256") or "").strip()
    status = (row.get("status") or "").strip()
    if not name or not url or not sha:
        skipped += 1
        continue
    if "NOT_PDF" in status or "user download" in status.lower() or "user-download" in status.lower():
        skipped += 1
        continue
    target = os.path.join(dest, name + ".pdf")
    if os.path.isfile(target):
        actual = hashlib.sha256(open(target, "rb").read()).hexdigest()
        if actual == sha:
            verified += 1
            continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "roadster-fetch/1"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        open(target, "wb").write(data)
        actual = hashlib.sha256(data).hexdigest()
        if actual != sha:
            print(f"  FAIL checksum {name}: {actual} != {sha}", file=sys.stderr)
            failed += 1
            os.remove(target)
        else:
            fetched += 1
            print(f"  fetched {name}.pdf ({len(data)} bytes, sha ok)")
    except Exception as exc:  # network or HTTP error
        print(f"  SKIP {name}: {exc}", file=sys.stderr)
        skipped += 1
print(f"done: fetched={fetched} verified={verified} skipped={skipped} failed={failed}")
if failed:
    sys.exit(1)
PY