from __future__ import annotations

from roadster.pipeline.engines import RunContext
from tests.known_answers.builders import claim, ctx


def test_dangling_reference_is_reported() -> None:
    xref = claim("x1", "cross_reference", text="Table 9.9", doc="D1")
    c = ctx(xref)
    from roadster.engines.xref.engine import XrefEngine

    out = XrefEngine().run(c)
    assert len(out) == 1
    assert out[0].rule_id == "XREF-DANGLING"
    assert "9.9" in out[0].reason_code


def test_resolved_reference_is_silent() -> None:
    xref = claim("x1", "cross_reference", text="Table 1.1", doc="D1")
    target = claim("t1", "table_caption", text="Table 1.1", doc="D2")
    c = ctx(xref, target)
    from roadster.engines.xref.engine import XrefEngine

    out = XrefEngine().run(c)
    assert out == []
