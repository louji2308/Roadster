"""Child-process entry point; parsed document contents stay on the local IPC pipe."""

import json
import os
import socket
import sys
from dataclasses import asdict
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any, TextIO


def install_socket_guard() -> None:
    def blocked(*args, **kwargs):
        raise PermissionError("network disabled in parser worker")

    class BlockedSocket(socket.socket):
        def __init__(self, *args, **kwargs):
            blocked()

    socket.socket = BlockedSocket  # type: ignore[misc]
    socket.create_connection = blocked


def reserve_stdout() -> TextIO:
    """Keep the real standard output for the JSON reply and send everything else to standard error.

    A library that logs or prints while it works (PaddleOCR writes its start-up lines to stdout) would
    otherwise be mixed into the reply and the parent could not parse it. Done on the file descriptor,
    so output from native code is moved too.
    """
    sys.stdout.flush()
    reply = os.dup(1)
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    return os.fdopen(reply, "w", encoding="utf-8", newline="")


def main() -> int:
    install_socket_guard()
    reply = reserve_stdout()
    try:
        request = json.load(sys.stdin)
        path = Path(request["path"])
        kind = request.get("kind", "pdf")
        payload: dict[str, Any]
        if kind == "pdf":
            # No pydantic here: importing the contract models is most of a child's start-up time.
            from roadster.extract.pdf import page_to_dict, read_pages

            requested = request.get("pages")
            numbers = None if requested is None else [int(number) for number in requested]
            read = read_pages(path, numbers, stitch=bool(request.get("stitch", True)))
            if not read.opened:
                payload = {
                    "pages": [],
                    "coverage": {
                        "rule_id": "extraction",
                        "eligible": 1,
                        "checked": 0,
                        "unassessed": 1,
                        "reviewed": 0,
                    },
                    "error": "UNREADABLE",
                }
            else:
                payload = {
                    "pages": [page_to_dict(page) for page in read.pages],
                    "coverage": {
                        "rule_id": "extraction",
                        "eligible": len(read.pages),
                        "checked": len(read.pages) - len(read.unreadable),
                        "unassessed": len(read.unreadable),
                        "reviewed": 0,
                        "unreadable_pages": list(read.unreadable),
                    },
                    "error": None,
                }
        elif kind == "pagecount":
            from roadster.extract.pdf import count_pages

            count = count_pages(path)
            if count is None:
                return 1
            payload = {"pages": count}
        elif kind in ("xlsx", "xls", "csv", "ods"):
            if kind == "csv":
                from roadster.extract.workbook import extract_csv
                payload = {"items": [asdict(cell) for cell in extract_csv(path)]}
            elif kind == "xls":
                from roadster.extract.workbook import extract_xls
                payload = {"items": [asdict(cell) for cell in extract_xls(path)]}
            elif kind == "ods":
                from roadster.extract.workbook import extract_ods
                payload = {"items": [asdict(cell) for cell in extract_ods(path)]}
            else:
                from roadster.extract.workbook import extract_workbook
                payload = {"items": [asdict(cell) for cell in extract_workbook(path)]}
        elif kind == "kmz":
            from roadster.extract.kmz import extract_placemarks

            payload = {"items": [asdict(item) for item in extract_placemarks(path)]}
        elif kind == "pptx":
            from roadster.extract.slides import extract_slide_text

            payload = {
                "items": [
                    {"slide": number, "text": text} for number, text in extract_slide_text(path)
                ]
            }
        elif kind == "recon":
            from roadster.extract.recon import inspect_structure

            payload = {"counts": inspect_structure(path)}
        else:
            return 1
        json.dump(payload, reply, default=_json_value, allow_nan=False)
        reply.flush()
        return 0
    except Exception:
        return 1


def _json_value(value):
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError("unsupported document value")


if __name__ == "__main__":
    raise SystemExit(main())
