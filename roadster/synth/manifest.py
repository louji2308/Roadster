"""Manifest assembly and schema validation.

The manifest is the ground truth L1A/L1B compare against: documents and their hashes,
one anchor per printed cell, the seeded defects with the anchors that expose them, and
counts for the coverage certificate. It is not a contract; the schema lives beside the
generated fixture.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import jsonschema

from roadster import REPO_ROOT
from roadster.synth.anchors import Anchor

SCHEMA_VERSION = "1.0.0"
GENERATOR_NAME = "roadster-synth"
SCHEMA_PATH = REPO_ROOT / "fixtures" / "synthetic" / "manifest.schema.json"


def decimal_text(value: Decimal | None) -> str | None:
    """Serialise a Decimal without exponent notation; ``None`` stays ``None``."""
    return None if value is None else format(value, "f")


def anchor_json(anchor: Anchor) -> dict[str, Any]:
    if anchor.page is not None and anchor.bbox is not None:
        location: dict[str, Any] = {
            "page": anchor.page,
            "bbox": [round(float(part), 2) for part in anchor.bbox],
        }
    else:
        location = {"sheet": anchor.sheet, "cell": anchor.cell}
    return {
        "id": anchor.id,
        "doc_id": anchor.doc_id,
        "revision": anchor.revision,
        "entity_type": anchor.entity_type,
        "entity_key": anchor.entity_key,
        "attribute": anchor.attribute,
        "literal": anchor.literal,
        "value_decimal": decimal_text(anchor.value_decimal),
        "unit": anchor.unit,
        "chainage_m": decimal_text(anchor.chainage_m),
        "basis": anchor.basis,
        "empty_state": anchor.empty_state,
        "location": location,
        "extractor": anchor.extractor,
        "confidence": anchor.confidence,
    }


def table_json(table: dict[str, Any]) -> dict[str, Any]:
    record: dict[str, Any] = {
        "doc_id": table["doc_id"],
        "rows": table["rows"],
        "cols": table["cols"],
    }
    if table.get("page") is not None:
        record["page"] = table["page"]
        record["bbox"] = [round(float(part), 2) for part in table["bbox"]]
    if table.get("sheet") is not None:
        record["sheet"] = table["sheet"]
    return record


def load_schema(path: Path | None = None) -> dict[str, Any]:
    schema_path = path or SCHEMA_PATH
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate(manifest: dict[str, Any], schema: dict[str, Any] | None = None) -> None:
    """Raise ``jsonschema.ValidationError`` when the manifest does not match the schema."""
    jsonschema.validate(manifest, schema or load_schema())


def dumps(manifest: dict[str, Any]) -> str:
    """Stable JSON text: fixed key order from the builder, two-space indent, newline."""
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def loads(text: str) -> dict[str, Any]:
    return json.loads(text)
