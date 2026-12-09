"""The recall statement: recall is printed as not measured unless a labelled set exists.

Only the existence of a file in ``<ROADSTER_PRIVATE>/labels`` is checked. The file is never
opened, and nothing from it reaches the output.
"""

from __future__ import annotations

from pathlib import Path

from roadster.privacy import private_root

LABELS_DIR = "labels"
NOT_MEASURED = "Recall: not measured — no labelled set for this run"
LABELLED_SET_PRESENT = (
    "Recall: labelled set present in the private labels folder; "
    "recall is not computed by this view"
)


def recall_statement(root: Path | None = None) -> str:
    base = private_root() if root is None else root
    labels = base / LABELS_DIR
    if labels.is_dir() and any(entry.is_file() for entry in labels.iterdir()):
        return LABELLED_SET_PRESENT
    return NOT_MEASURED
