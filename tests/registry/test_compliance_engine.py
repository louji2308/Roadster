from __future__ import annotations

from datetime import date

from contracts.models import Candidate, Mode
from roadster.engines.compliance import ComplianceEngine
from roadster.pipeline.engines import Abstention, DiscoveredEngine, RunContext, run_engines
from roadster.registry.loader import load_registry

from tests.registry._fixtures import Ctx, claim, provision

SHOULDER = "shoulder_width_m"
BID = date(2021, 6, 1)


def _two_editions() -> tuple:  # type: ignore[type-arg]
    return (
        provision("PROV-SHOULDER-OPEN-MORTH-2020", threshold="1.5", issue="2020-07-17"),
        provision(
            "PROV-SHOULDER-PAVED-OPEN-SP73-2018",
            authority="IRC_CODE",
            issue="2021-01-01",
            threshold="2.5",
        ),
    )


def _engine() -> ComplianceEngine:
    return ComplianceEngine(mode=Mode.REAL, dpr_date=date(2021, 6, 1))


def _run(value: str | None, provisions: tuple) -> list[Candidate]:  # type: ignore[type-arg]
    ctx = Ctx(claims=(claim("C1", SHOULDER, value),), provisions=provisions, bid_date=BID)
    return _engine().run(ctx)


def test_shoulder_example_is_authority_conflict_when_editions_disagree_on_compliance() -> None:
    out = _run("2.0", _two_editions())
    assert len(out) == 1
    assert out[0].rule_id == "RC-SHOULDER-WIDTH"
    assert out[0].reason_code == "AUTHORITY_CONFLICT"
    assert out[0].mode is Mode.REAL


def test_value_compliant_under_every_edition_emits_nothing() -> None:
    assert _run("3.0", _two_editions()) == []


def test_value_failing_under_every_edition_is_non_compliant() -> None:
    assert [c.reason_code for c in _run("1.0", _two_editions())] == ["NON_COMPLIANT"]


def test_single_edition_breach_is_non_compliant_under_winner() -> None:
    only = (provision("PROV-SHOULDER-OPEN-MORTH-2020", threshold="1.5", issue="2020-07-17"),)
    assert [c.reason_code for c in _run("1.2", only)] == ["NON_COMPLIANT"]


def test_single_edition_compliant_emits_nothing() -> None:
    only = (provision("PROV-SHOULDER-OPEN-MORTH-2020", threshold="1.5", issue="2020-07-17"),)
    assert _run("1.8", only) == []


def test_claim_with_other_attribute_is_ignored() -> None:
    ctx = Ctx(claims=(claim("C1", "lane_width_m", "1.0"),), provisions=_two_editions())
    assert _engine().run(ctx) == []


def test_claim_without_numeric_value_is_ignored() -> None:
    ctx = Ctx(claims=(claim("C1", SHOULDER, None, text="see note"),), provisions=_two_editions())
    assert _engine().run(ctx) == []


def test_missing_bid_date_abstains_on_the_record_and_emits_no_candidate() -> None:
    # A candidate with no bid date could never be challenged, so none is emitted; the
    # abstention is recorded with its reason instead (AGENTS 2.6, PLAN D-45 item 5).
    ctx = RunContext(
        claims=(claim("C1", SHOULDER, "2.0"),),
        provisions=_two_editions(),
        bid_date=None,
    )
    abstentions: list[Abstention] = []
    out = run_engines(
        [DiscoveredEngine("compliance", ComplianceEngine(mode=Mode.REAL), None)],
        ctx,
        [],
        abstentions,
    )
    assert out == []
    assert [(a.rule_id, a.claim_ids) for a in abstentions] == [("RC-SHOULDER-WIDTH", ("C1",))]
    assert "no bid date" in abstentions[0].reason


def test_engine_never_sets_severity() -> None:
    assert "severity" not in Candidate.model_fields
    assert all("severity" not in c.model_dump() for c in _run("2.0", _two_editions()))


def test_disabled_cards_are_not_evaluated() -> None:
    engine = ComplianceEngine(mode=Mode.REAL, dpr_date=date(2021, 6, 1))
    assert all(c.status != "DISABLED" for c in engine._cards)


def test_edition_citation_mismatch_emits_edition_cite_candidate() -> None:
    registry_provisions = (
        provision(
            "PROV-SHOULDER-PAVED-OPEN-SP73-2018",
            authority="IRC_CODE",
            issue="2018-01-01",
            threshold="2.5",
            citation="IRC:SP:73-2018",
        ),
    )
    cited = claim("C2", "specification", None, text="as per IRC:SP:73-2015")
    ctx = Ctx(claims=(cited,), provisions=registry_provisions)
    out = _engine().run(ctx)
    edition = [c for c in out if c.family == "EDITION-CITE"]
    assert len(edition) == 1 and edition[0].reason_code == "INCONSISTENT_EDITION"


def test_run_with_trace_exposes_explanation_per_claim() -> None:
    ctx = Ctx(claims=(claim("C1", SHOULDER, "2.0"),), provisions=_two_editions(), bid_date=BID)
    _, trace = _engine().run_with_trace(ctx)
    resolution = trace[0]["resolution"]
    assert resolution["authority_conflict"] is True
    assert trace[0]["breaches"] == {
        "PROV-SHOULDER-OPEN-MORTH-2020": False,
        "PROV-SHOULDER-PAVED-OPEN-SP73-2018": True,
    }


def test_default_registry_builds_engine() -> None:
    assert load_registry().cards
    assert ComplianceEngine().run(Ctx(claims=(), provisions=())) == []
