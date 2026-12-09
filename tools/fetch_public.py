"""Fetch PUBLIC NHAI/MoRTH reference documents into data/public/ (gitignored).

Windows-friendly replacement for tools/fetch_public.sh (stdlib only).
Default is a dry run: print the source list and exit. Pass --download to fetch.
Every attempted URL gets one row in data/public/MANIFEST.csv, including failures.
Never touches sample data: only the public URLs below are requested.
"""

from __future__ import annotations

import csv
import hashlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "data" / "public"
MANIFEST = DEST / "MANIFEST.csv"
TIMEOUT_S = 60
USER_AGENT = "Roadster-public-fetch/0.1 (public reference documents; local research)"
FIELDS = ["name", "url", "retrieved_on", "bytes", "sha256", "status"]
DISALLOW_ALL = ["User-agent: *", "Disallow: /"]
ALLOW_ALL = ["User-agent: *", "Allow: /"]

# (short name, source id in docs/Idea.md section 9, URL)
SOURCES = [
    ("r9_dpr_consultancy_rfp", "R9", "https://morth.nic.in/sites/default/files/1-CCC-130.247-%20DPR%20RFP.pdf"),
    ("r18_nhai_schedules_a_to_d", "R18", "https://nhai.gov.in/nhai/sites/default/files/2020/Schedules_New_A_to_D.pdf"),
    ("r18_nhai_technical_schedules_a_d_h", "R18", "https://nhai.gov.in/nhai/sites/default/files/2020/Technical_Schedules_A-D_H.pdf"),
    ("r18_nhidcl_modified_technical_schedules", "R18", "https://www.nhidcl.com/sites/default/files/tenders/tendors/uploads/3325a/ModifiedTechnicalSchedules.pdf"),
    ("r21_morth_shoulder_width_letter", "R21", "https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf"),
    ("r22_morth_compendium_302_11", "R22", "https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/302.11%20-%2026.7.84.pdf"),
    ("r22_scribd_module_2_part_2", "R22", "https://www.scribd.com/document/729275742/Module-2-Part-2"),
    ("r22_infralens_irc_73", "R22", "https://infralens.in/code/IRC-73"),
]


def robots_allows(url: str, cache: dict[str, urllib.robotparser.RobotFileParser]) -> bool:
    parts = urllib.parse.urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    if origin not in cache:
        parser = urllib.robotparser.RobotFileParser()
        parser.set_url(f"{origin}/robots.txt")
        try:
            req = urllib.request.Request(f"{origin}/robots.txt", headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                parser.parse(resp.read().decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                parser.parse(DISALLOW_ALL)
            else:
                parser.parse(ALLOW_ALL)
        except (urllib.error.URLError, OSError, TimeoutError):
            parser.parse(ALLOW_ALL)
        cache[origin] = parser
    return cache[origin].can_fetch(USER_AGENT, url)


def fetch(url: str) -> tuple[bytes | None, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            content_type = (resp.headers.get_content_type() or "unknown").replace("/", "-")
            body = resp.read()
            if body.startswith(b"%PDF") or body.lstrip()[:5] == b"%PDF-":
                return body, "OK"
            return body, f"NOT_PDF_{content_type}"
    except urllib.error.HTTPError as exc:
        return None, f"HTTP_{exc.code}"
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, TimeoutError):
            return None, "TIMEOUT"
        return None, f"NETWORK_{type(reason).__name__}"
    except TimeoutError:
        return None, "TIMEOUT"


def append_manifest(rows: list[dict[str, str]]) -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    new_file = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str]) -> int:
    print("Public source manifest (no sample content is fetched):")
    for name, src_id, url in SOURCES:
        print(f"  {src_id:<4} {name:<42} {url}")
    if "--download" not in argv:
        print("dry run - pass --download to fetch into data/public/ (gitignored)")
        return 0

    today = date.today().isoformat()
    cache: dict[str, urllib.robotparser.RobotFileParser] = {}
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    ok = 0
    for name, _src_id, url in SOURCES:
        if url in seen:
            continue
        seen.add(url)
        row = {"name": name, "url": url, "retrieved_on": today, "bytes": "", "sha256": "", "status": ""}
        if not robots_allows(url, cache):
            row["status"] = "ROBOTS_DISALLOWED"
        else:
            data, status = fetch(url)
            if data is not None and status == "OK":
                DEST.mkdir(parents=True, exist_ok=True)
                (DEST / f"{name}.pdf").write_bytes(data)
                row["bytes"] = str(len(data))
                row["sha256"] = hashlib.sha256(data).hexdigest()
            row["status"] = status
        if row["status"] == "OK":
            ok += 1
        rows.append(row)
        print(f"{name}: {row['status']}" + (f" ({row['bytes']} bytes)" if row["bytes"] else ""))

    append_manifest(rows)
    print(f"attempted={len(rows)} ok={ok} failed={len(rows) - ok} manifest={MANIFEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
