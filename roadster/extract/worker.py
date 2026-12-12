"""Child-process entry point; parsed document contents stay on the local IPC pipe."""

import json
import socket
import sys
from dataclasses import asdict
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path


def install_socket_guard() -> None:
    def blocked(*args, **kwargs):
        raise PermissionError("network disabled in parser worker")

    class BlockedSocket(socket.socket):
        def __init__(self, *args, **kwargs):
            blocked()

    socket.socket = BlockedSocket  # type: ignore[misc]
    socket.create_connection = blocked


def main() -> int:
    install_socket_guard()
    try:
        request = json.load(sys.stdin)
        path = Path(request["path"])
        kind = request.get("kind", "pdf")
        if kind == "pdf":
            from roadster.extract.pdf import extract_pdf

            requested = request.get("pages")
            numbers = None if requested is None else [int(number) for number in requested]
            result = extract_pdf(path, numbers)
            payload = {
                "pages": [asdict(page) for page in result.pages],
                "coverage": result.coverage.model_dump(mode="json"),
                "error": result.error,
            }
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
        json.dump(payload, sys.stdout, default=_json_value, allow_nan=False)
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
