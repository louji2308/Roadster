"""Manifest-free inventory uses synthetic inputs only."""

import json
import zipfile
from pathlib import Path

from roadster.pipeline.folder_ingest import stage_folder


def test_inventory_abstains_on_bad_headers_and_unknown_extensions(tmp_path: Path) -> None:
    folder = tmp_path / "sample"
    folder.mkdir()
    (folder / "bad.pdf").write_bytes(b"not a pdf")
    (folder / "other.txt").write_bytes(b"unrecognised")
    (folder / "valid.pdf").write_bytes(b"%PDF-1.4\n")
    with zipfile.ZipFile(folder / "map.kmz", "w") as archive:
        archive.writestr("doc.kml", "<kml/>")
    output = tmp_path / "output"
    with stage_folder(folder, output) as staged:
        manifest = json.loads((staged / "manifest.json").read_text())
        inventory = json.loads((output / "folder-inventory.json").read_text())
        assert len(manifest["documents"]) == len(inventory) == 4
        assert sorted(item["reason"] for item in inventory) == [
            "INVALID_HEADER", "OK", "OK", "UNSUPPORTED_EXTENSION"
        ]
        assert all(len(item["sha256"]) == 64 and item["size"] > 0 for item in inventory)
        assert any(item["type"] == "KMZ" for item in manifest["documents"])
