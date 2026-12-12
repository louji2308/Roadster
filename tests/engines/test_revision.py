from __future__ import annotations

from roadster.pipeline.engines import RunContext
from tests.known_answers.builders import claim, ctx


def test_revision_change_reported_not_inconsistency() -> None:
    a = claim("a1", "shoulder_width_m", number="5.5", doc="D1")
    b = claim("b1", "shoulder_width_m", number="6.0", doc="D2")
    rc = RunContext(
        claims=(a, b),
        document_lineage={"D1": "BASE", "D2": "BASE"},
        mode=__import__("contracts.models", fromlist=["Mode"]).Mode.REAL,
    )
    from roadster.engines.revision.engine import RevisionLineageEngine

    out = RevisionLineageEngine().run(rc)
    assert len(out) == 1
    assert out[0].rule_id == "REVISION-CHANGE"


def test_same_revision_no_finding() -> None:
    a = claim("a1", "shoulder_width_m", number="5.5", doc="D1")
    b = claim("b1", "shoulder_width_m", number="5.5", doc="D2")
    rc = RunContext(
        claims=(a, b),
        document_lineage={"D1": "BASE", "D2": "BASE"},
        mode=__import__("contracts.models", fromlist=["Mode"]).Mode.REAL,
    )
    from roadster.engines.revision.engine import RevisionLineageEngine

    out = RevisionLineageEngine().run(rc)
    assert out == []
