"""Entity keys: how cross-document engines recognise the same entity in two documents.

A key must not depend on the document, so the same structure in two documents shares one key.
Anchors keep the document id; keys do not. Engines that group claims of one document filter on
``anchor.doc_id`` explicitly, never on the key.
"""

from __future__ import annotations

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
