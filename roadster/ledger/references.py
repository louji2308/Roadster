"""Identifiers shared by printed reference and caption readers."""

LABEL = (
    r"(?P<kind>Table|Drawing|Annexure|Schedule|Clause|Chapter|Figure|Section)"
    r"\s+(?:No\.?\s*)?(?P<number>[A-Za-z0-9]+(?:[.\-/][A-Za-z0-9]+)*)"
)
TARGET_ATTRIBUTES = {
    "table": "table_caption",
    "figure": "figure_caption",
    "drawing": "drawing_number",
    "schedule": "schedule_caption",
    "annexure": "annexure_heading",
    "section": "section_heading",
    "chapter": "section_heading",
    "clause": "section_heading",
}
DOCUMENT_LOCAL = frozenset({"table", "figure", "section", "chapter", "clause"})


def reference_key(kind: str, number: str) -> str:
    return f"{kind.casefold()} {number.casefold()}"


def is_identifier(kind: str, number: str) -> bool:
    return any(character.isdigit() for character in number) or (
        kind in {"annexure", "schedule"} and len(number) == 1
    )
