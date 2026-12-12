"""Revision lineage: two revisions of one document are a revision change, not an inconsistency.

Documents sharing a base id in ``RunContext.document_lineage`` are treated as
revisions of one another. When the same entity/attribute differs between two
revisions, a ``REVISION-CHANGE`` candidate is emitted (instead of an
``ATTR-DRIFT`` inconsistency, which the consistency engine skips for such pairs).
Unchanged pages reuse cached extraction via the page store (U-1-02).
"""