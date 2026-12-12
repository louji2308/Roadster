"""Stage a manifest-free folder without modifying its contents."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from roadster.pipeline.cache import sha256_file


def _classify(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix not in {".pdf", ".xlsx", ".xls", ".csv", ".ods", ".docx", ".kmz", ".pptx"}:
        return "OTHER", "UNSUPPORTED_EXTENSION"
    with path.open("rb") as stream:
        header = stream.read(8)
    if suffix == ".pdf":
        return ("OTHER", "OK") if header.startswith(b"%PDF-") else ("OTHER", "INVALID_HEADER")
    if suffix == ".csv":
        return "OTHER", "OK"
    if suffix in (".xls",):
        return "OTHER", "OK"
    if suffix == ".ods":
        return "OTHER", "OK"
    if not header.startswith(b"PK\x03\x04"):
        return "OTHER", "INVALID_HEADER"
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            marker = {".xlsx": "xl/", ".pptx": "ppt/", ".docx": "word/", ".kmz": None}[suffix] if suffix not in (".csv", ".xls", ".ods") else None
            valid = (
                any(name.lower().endswith(".kml") for name in names)
                if marker is None
                else any(name.startswith(marker) for name in names)
            )
    except (OSError, zipfile.BadZipFile):
        valid = False
    if not valid:
        return "OTHER", "INVALID_CONTAINER"
    return {".xlsx": "OTHER", ".xls": "OTHER", ".csv": "OTHER", ".ods": "OTHER", ".docx": "OTHER", ".kmz": "KMZ", ".pptx": "SLIDES"}[suffix], "OK"


@contextmanager
def stage_folder(folder: Path, output: Path) -> Iterator[Path]:
    """Inventory files and supply the existing pipeline with a private staged manifest."""
    with tempfile.TemporaryDirectory(prefix="roadster-stage-", dir=folder.parent) as temporary:
        stage = Path(temporary)
        entries: list[dict[str, Any]] = []
        inventory: list[dict[str, Any]] = []
        for index, path in enumerate(sorted(folder.rglob("*"))):
            if path.is_symlink():
                raise ValueError("symbolic links are not accepted")
            if not path.is_file():
                continue
            digest = sha256_file(path)
            doc_type, reason = _classify(path)
            extension = path.suffix.lower()
            identifier = hashlib.sha256(
                (path.relative_to(folder).as_posix() + "\0" + digest).encode()
            ).hexdigest()
            suffix = extension if reason == "OK" else ".unsupported"
            name = f"{index}{suffix}"
            target = stage / name
            try:
                os.link(path, target)
            except OSError:
                shutil.copyfile(path, target)
            inventory.append(
                {"id": identifier, "sha256": digest, "size": path.stat().st_size,
                 "extension": extension, "reason": reason}
            )
            entries.append(
                {"id": identifier, "path": name, "sha256": digest,
                 "type": doc_type, "revision": "unknown"}
            )
        manifest = {"mode": "REAL", "project": {"code": "UNKNOWN"}, "documents": entries}
        (stage / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        output.mkdir(parents=True, exist_ok=True)
        (output / "folder-inventory.json").write_text(
            json.dumps(inventory, sort_keys=True), encoding="utf-8"
        )
        yield stage
