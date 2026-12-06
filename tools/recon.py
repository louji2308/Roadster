"""Structure-only inventory; never print document names, text or values."""

import argparse
import json
from pathlib import Path

from roadster.extract.isolation import recon_document_isolated


def inventory(paths: list[Path]) -> dict[str, int]:
    counts = dict.fromkeys(
        (
            "files",
            "pdf_pages",
            "text_pages",
            "ruled_tables",
            "sheets",
            "formulas",
            "errors",
            "unreadable",
        ),
        0,
    )
    for path in paths:
        counts["files"] += 1
        result = recon_document_isolated(path)
        if result is None:
            counts["unreadable"] += 1
        else:
            for key, value in result.items():
                counts[key] += value
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(inventory(args.paths), sort_keys=True))


if __name__ == "__main__":
    main()
