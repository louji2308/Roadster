from __future__ import annotations

from decimal import Decimal

from contracts.models import Basis, Mode
from roadster.pipeline.engines import RunContext
from tests.known_answers.builders import claim


def test_unit_mismatch_reported() -> None:
    a = claim("a1", "length_m", number="100", doc="D1")
    a = a.model_copy(update={"unit": "m"})
    b = claim("b1", "length_m", number="0.1", doc="D2")
    b = b.model_copy(update={"unit": "km"})
    rc = RunContext(claims=(a, b), mode=Mode.REAL)
    from roadster.engines.units.engine import UnitMismatchEngine

    out = UnitMismatchEngine().run(rc)
    assert len(out) == 1
    assert out[0].rule_id == "UNIT-MISMATCH"


def test_same_unit_silent() -> None:
    a = claim("a1", "length_m", number="100", doc="D1").model_copy(update={"unit": "m"})
    b = claim("b1", "length_m", number="100", doc="D2").model_copy(update={"unit": "m"})
    rc = RunContext(claims=(a, b), mode=Mode.REAL)
    from roadster.engines.units.engine import UnitMismatchEngine

    out = UnitMismatchEngine().run(rc)
    assert out == []
