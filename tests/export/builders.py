"""Inline findings for export tests: the real engine runs on synthetic SYN-* claims. No sample content."""

from __future__ import annotations

from contracts.models import Finding

from roadster.skeptic import SkepticContext, load_policy, run
from tests.skeptic.factories import candidate, claim, provision


def findings() -> list[Finding]:
    claims = [
        claim("a", "10.00", entity="SYN-CH-001", doc_id="SYN-DOC-A", extractor="ext-a"),
        claim("b", "12.00", entity="SYN-CH-001", doc_id="SYN-DOC-B", extractor="ext-b"),
        claim("c", "10.50", entity="SYN-CH-002", doc_id="SYN-DOC-A", extractor="ext-a"),
        claim("d", "11.00", entity="SYN-CH-002", doc_id="SYN-DOC-B", extractor="ext-b"),
    ]
    ctx = SkepticContext(provisions=(provision(threshold="12.00"),))
    candidates = [
        candidate("a", "b", family="SYN-FAMILY-X", rule="SYN-RULE-X"),
        candidate("c", "d", reason="BELOW_THRESHOLD"),
    ]
    return run(candidates, claims, ctx=ctx, policy=load_policy())
