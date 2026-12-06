"""Content-hash step cache: a step is skipped when its key and its output are unchanged."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

RUN_STATE = "run.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def key_for(*parts: object) -> str:
    """Stable key over JSON-serialisable parts."""

    return sha256_bytes(json.dumps(parts, sort_keys=True, default=str).encode("utf-8"))


def write_json(path: Path, payload: Any) -> None:
    text = json.dumps(payload, sort_keys=True, indent=1, ensure_ascii=False, default=str)
    path.write_bytes((text + "\n").encode("utf-8"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class StepCache:
    """Remembers, per step, the input key and the output content hash in ``run.json``."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._path = root / RUN_STATE
        self._state: dict[str, dict[str, Any]] = (
            read_json(self._path) if self._path.is_file() else {}
        )

    def cached(self, step: str, key: str, output: Path, *, check_content: bool = True) -> bool:
        entry = self._state.get(step)
        if entry is None or entry.get("key") != key or not output.is_file():
            return False
        return not check_content or sha256_file(output) == entry.get("output")

    def record(self, step: str, key: str, output: Path, *, check_content: bool = True) -> None:
        digest = sha256_file(output) if check_content else None
        self._state[step] = {"key": key, "output": digest}
        write_json(self._path, self._state)
