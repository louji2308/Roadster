"""Child-process entry point; parsed document contents stay on the local IPC pipe."""

import json
import socket
import sys
from dataclasses import asdict
from pathlib import Path


def install_socket_guard() -> None:
    def blocked(*args, **kwargs):
        raise PermissionError("network disabled in parser worker")

    socket.socket = blocked  # type: ignore[misc,assignment]
    socket.create_connection = blocked


def main() -> int:
    install_socket_guard()
    from roadster.extract.pdf import extract_pdf

    try:
        request = json.load(sys.stdin)
        result = extract_pdf(Path(request["path"]))
        payload = {
            "pages": [asdict(page) for page in result.pages],
            "coverage": result.coverage.model_dump(mode="json"),
            "error": result.error,
        }
        json.dump(payload, sys.stdout)
        return 0
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
