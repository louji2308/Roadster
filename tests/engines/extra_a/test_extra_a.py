from dataclasses import replace
from decimal import Decimal

from contracts.models import Basis
from roadster.engines.extra_a import engine


def test_seed_defects(seed0):
    candidates = engine.run(seed0)
    expected = {
        "CHAINAGE-LIMITS": {"anc-f255c52017227b50", "anc-10af50691dc72795"},
        "COUNT-MISMATCH": {"anc-928bf045fd4124ea", "anc-51c6cb6b2be2b337"},
        "EDITION-CITATION": {"anc-e729f559eaaa98c1", "anc-5c7561d74da14436"},
    }
    for rule, ids in expected.items():
        assert any(c.rule_id == rule and set(c.claim_ids) == ids for c in candidates)


def test_hard_negatives_and_limits(seed0):
    by_id = {c.id: c for c in seed0.claims}
    limits = by_id["anc-10af50691dc72795"]
    existing = by_id["anc-787aabab957d4596"].model_copy(
        update={"chainage_m": Decimal("12900"), "basis": Basis.EXISTING}
    )
    endpoint = existing.model_copy(update={"chainage_m": Decimal("12000"), "basis": Basis.DESIGN})
    old_citation = by_id["anc-e729f559eaaa98c1"]
    bid_date = by_id["anc-88e3f212559523fd"]
    nil = by_id["anc-8c66bdc28a284fc9"]
    ctx = replace(seed0, claims=(limits, existing, endpoint, old_citation, bid_date, nil))
    assert engine.run(ctx) == []
