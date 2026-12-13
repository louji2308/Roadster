"""Entity keys: how cross-document engines recognise the same entity in two documents.

A key must not depend on the document, so the same structure in two documents shares one key.
Anchors keep the document id; keys do not. Engines that group claims of one document filter on
``anchor.doc_id`` explicitly, never on the key.
"""

from __future__ import annotations

import re
from decimal import Decimal

from roadster.ledger.chainage import format_chainage

LOCAL_PREFIX = "local:"
LOCAL_ROW_ATTRIBUTES = frozenset({"serial_no"})


def shared_key(*, code: str | None, chainage_m: Decimal | None) -> str | None:
    """The document-independent key of a row: its structure code, else its canonical chainage.

    A structure code (``BR-02``) names the structure. Without one, the chainage (normalised by
    :func:`format_chainage`, e.g. ``Km 12+340``) locates it. Neither is ever the document id.
    Returns None when the row has neither, so the caller must use :func:`document_local_key`.
    """

    if code:
        return code
    if chainage_m is not None:
        return format_chainage(chainage_m)
    return None


def document_local_key(doc_id: str, *scope: str) -> str:
    """A key valid only inside one document: the document id, a ``local:`` marker and the position.

    Used for rows that have no shared key, and for rows whose shared key repeats within the same
    table (the match would be a guess). Cross-document engines must never compare these keys.
    """

    return "#".join((LOCAL_PREFIX + doc_id, *scope))


def is_document_local(key: str) -> bool:
    return key.startswith(LOCAL_PREFIX)


_DOC_HASH = re.compile(r"-[0-9a-f]{6}$")
_SCOPE_PARTS = (
    (re.compile(r"p(\d+)"), lambda n: f"page {n}"),
    (re.compile(r"t(\d+)"), lambda n: f"table {n + 1}"),
    (re.compile(r"r(\d+)"), lambda n: f"row {n + 1}"),
    (re.compile(r"placemark(\d+)"), lambda n: f"placemark {n + 1}"),
)


def describe_key(key: str) -> str:
    """A readable name for an entity key; a shared key (``BR-02``) is already one.

    A document-local key is an internal address (``local:<doc>#p1#t0#r1``). It reads as the document
    name without its hash, then the page, table and row it points at (spreadsheet numbering: the
    header row is row 1).
    """

    if not is_document_local(key):
        return key
    document, *scope = key[len(LOCAL_PREFIX) :].split("#")
    parts: list[str] = []
    for token in scope:
        for pattern, name in _SCOPE_PARTS:
            matched = pattern.fullmatch(token)
            if matched:
                parts.append(name(int(matched.group(1))))
                break
    name_of_document = _DOC_HASH.sub("", document) or document
    return f"{name_of_document} ({', '.join(parts)})" if parts else name_of_document
