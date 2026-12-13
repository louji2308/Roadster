"""Turn engine candidates into Findings: refute, assign verdict, severity and confidence level, narrate."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256

from contracts.models import (
    Candidate,
    Claim,
    Finding,
    FindingValue,
    ModelStamp,
    Provision,
    Refutation,
    Rounding,
    Verdict,
)

from roadster.ledger.units import comparable_quantities, source_unit
from roadster.scribe import render
from roadster.skeptic.policy import SeverityPolicy, load_policy
from roadster.skeptic.refutations import SkepticContext, agreeing_reads, run_checks
from roadster.skeptic.scribe_check import ScribeRejected, check_wording
from roadster.skeptic.verdict import (
    assign_severity,
    assign_verdict,
    confidence_level,
)

ENGINE_VERSION = "skeptic-1"
LADDER_RULES = frozenset({"PREC-AMBIGUOUS"})
PRECEDENCE_PREFIX = "PRECEDENCE AMBIGUOUS: "
# Rules whose evidence is a recomputation or a comparison made under Clause 1.3.
ROUNDING_RULES = frozenset({"ARITH-TOTAL", "NUM-WORDS", "DERIVATION", "BOQ-QTY-LENGTH"})
ROUNDING_STAGE = "clause 1.3 recomputation and comparison at two decimal places"
SUGGESTED_ACTION: dict[Verdict, str] = {
    Verdict.CONFLICT: "Officer to confirm the governing value and correct the document that disagrees.",
    Verdict.NON_COMPLIANT: "Officer to confirm the provision and whether the stated value meets it.",
    Verdict.AUTHORITY_CONFLICT: "Officer to resolve which authority governs; the system does not choose.",
    Verdict.LEGITIMATE_DIFFERENCE: "No action expected; recorded for transparency.",
    Verdict.INCONCLUSIVE: "Officer must resolve; the evidence is not enough for a finding.",
    Verdict.VERIFIED: "No action required.",
}


def finding_id(rule_id: str, claim_ids: Iterable[str]) -> str:
    body = json.dumps([rule_id, sorted(set(claim_ids))], separators=(",", ":"))
    return sha256(body.encode("utf-8")).hexdigest()


def finding_rule_ids(finding: Finding) -> tuple[str, ...]:
    """Rule results exposed by this review item, including a grouped precedence check."""
    if finding.rule_id == "ATTR-DRIFT" and finding.prediction_at_dpr_stage:
        return (finding.rule_id, "PREC-AMBIGUOUS")
    return (finding.rule_id,)


def _provision_for(candidate: Candidate, ctx: SkepticContext) -> Provision | None:
    for provision in ctx.provisions:
        if provision.parameter == candidate.family and (
            ctx.bid_date is None
            or (
                (provision.effective_from is None or provision.effective_from <= ctx.bid_date)
                and (provision.effective_to is None or provision.effective_to >= ctx.bid_date)
            )
        ):
            return provision
    return None


def _show(claim: Claim) -> str:
    return f"{claim.literal} {claim.unit}" if claim.unit else claim.literal


def _reading(claim: Claim) -> tuple[object, str]:
    value: object = claim.chainage_m if claim.chainage_m is not None else claim.value_decimal
    if value is None:
        value = " ".join((claim.value_text or claim.literal).split()).lower()
    return value, claim.unit or ""


def _unit_note(left: Claim, right: Claim) -> str:
    labels = f"Source A uses {left.unit}. Source B uses {right.unit}."
    a, b = source_unit(left), source_unit(right)
    if a and b and a.canonical != b.canonical:
        return f"{labels} These units measure different quantities and cannot be converted."
    values = comparable_quantities(left, right)
    if a is None or values is None:
        return f"{labels} A common unit could not be established."
    return f"{labels} Converted at two decimal places, A is {values[0]} {a.canonical} and B is {values[1]} {a.canonical}."


def _precedence_note(candidate: Candidate) -> str:
    detail = candidate.reason_code.removeprefix(PRECEDENCE_PREFIX)
    if detail == candidate.reason_code:
        detail = "no single governing source was established"
    elif detail.isupper():
        detail = detail.lower()
    return f"DPR precedence check (PREC-AMBIGUOUS): {detail}."


def _first_difference(group: list[Claim]) -> tuple[Claim, Claim] | None:
    """The first two claims whose readings differ; None when every reading is identical."""
    for index, first in enumerate(group):
        for second in group[index + 1 :]:
            if _reading(first) != _reading(second):
                return first, second
    return None



def _verified_wording(text: str, payload: dict[str, str]) -> str:
    """Return the rendered wording only if every number and rule id in it is in the payload."""
    try:
        return check_wording(text, payload)
    except ScribeRejected:
        return "Observation wording could not be verified against its evidence; see the evidence pair."

@dataclass(frozen=True)
class Unchallenged:
    """A candidate the Skeptic could not turn into a finding. It is recorded, never dropped silently."""

    rule_id: str
    reason: str
    claim_ids: tuple[str, ...]


ONE_READING_REASON = (
    "one reading only: a finding needs two readings to compare, so the candidate was not challenged"
)
MISSING_CLAIM_REASON = "a claim this candidate cites is not in the ledger; the candidate was not challenged"


def _anchored_group(candidate: Candidate, index: Mapping[str, Claim]) -> tuple[list[Claim], bool]:
    """The claims a candidate can compare, and whether every cited claim was found."""
    missing = [cid for cid in candidate.claim_ids if cid not in index]
    resolved: dict[str, Claim] = {cid: index[cid] for cid in candidate.claim_ids if cid in index}
    if len(resolved) < 2:
        for claim in list(resolved.values()):
            for derived_id in claim.derived_from:
                if derived_id in index:
                    resolved.setdefault(derived_id, index[derived_id])
    return list(resolved.values()), not missing


def challenge(
    candidate: Candidate,
    index: Mapping[str, Claim],
    ctx: SkepticContext,
    policy: SeverityPolicy,
) -> Finding | None:
    group, all_found = _anchored_group(candidate, index)
    if len(group) < 2:
        # One reading cannot be compared with anything, and a Finding needs two anchors.
        return None
    difference = _first_difference(group)
    pair = difference if difference is not None else (group[0], group[1])
    complete = all_found and difference is not None

    checks = run_checks(candidate, group, ctx)
    verdict = assign_verdict(candidate, checks, complete=complete)
    provenance = ctx.provenance.get(candidate.rule_id)
    reads = agreeing_reads(group)
    severity = assign_severity(candidate, verdict, checks, provenance, reads, policy)
    provision = _provision_for(candidate, ctx)

    raw = min(c.anchor.confidence for c in pair)
    if verdict is Verdict.INCONCLUSIVE:
        raw *= 0.5
    level = confidence_level(raw, reads, checks)
    payload = {
        "subject": f"{pair[0].entity_key} {pair[0].attribute}",
        "doc_a": pair[0].anchor.doc_id,
        "value_a": _show(pair[0]),
        "doc_b": pair[1].anchor.doc_id,
        "value_b": _show(pair[1]),
        "provision": provision.id if provision else "not determined",
        "threshold": f"{provision.threshold} {provision.unit}" if provision else "not determined",
    }
    wording = render(verdict, payload)
    if candidate.rule_id == "UNIT-MISMATCH":
        payload["unit_comparison"] = _unit_note(*pair)
        wording += " " + payload["unit_comparison"]
    elif candidate.rule_id in LADDER_RULES:
        payload["precedence"] = _precedence_note(candidate)
        wording += " " + payload["precedence"]
    return Finding(
        id=finding_id(candidate.rule_id, candidate.claim_ids),
        rule_id=candidate.rule_id,
        family=candidate.family,
        verdict=verdict,
        severity=severity,
        confidence_level=level,
        evidence_pair=(pair[0].anchor, pair[1].anchor),
        values=[
            FindingValue(
                claim_id=c.id, literal=c.literal, normalized_decimal=c.value_decimal, unit=c.unit
            )
            for c in pair
        ],
        governing_source=provision.citation if provision else None,
        prediction_at_dpr_stage=candidate.rule_id in LADDER_RULES,
        rounding=(
            Rounding(stage=ROUNDING_STAGE, decimal_places=2, mode="ROUND_HALF_UP")
            if candidate.rule_id in ROUNDING_RULES
            else None
        ),
        provision_ref=provision.id if provision else None,
        suggested_action=SUGGESTED_ACTION[verdict],
        refutations=[Refutation(test=c.test, outcome=c.outcome, note=c.note) for c in checks],
        model_stamp=ModelStamp(
            rule_version=f"policy-v{policy.version}",
            engine_version=ENGINE_VERSION,
        ),
        observation_text=_verified_wording(wording, payload),
        mode=candidate.mode,
    )


def run_detailed(
    candidates: Iterable[Candidate],
    claims: Iterable[Claim],
    *,
    ctx: SkepticContext | None = None,
    policy: SeverityPolicy | None = None,
) -> tuple[list[Finding], list[Unchallenged]]:
    """Challenge each candidate. Returns the findings and every candidate that became none."""
    ctx = SkepticContext() if ctx is None else ctx
    policy = load_policy() if policy is None else policy
    index = {claim.id: claim for claim in claims}
    findings: dict[str, Finding] = {}
    precedence_matches: dict[str, tuple[str, str]] = {}
    unchallenged: list[Unchallenged] = []
    for candidate in candidates:
        finding = challenge(candidate, index, ctx, policy)
        if finding is not None:
            findings.setdefault(finding.id, finding)
            if candidate.rule_id in LADDER_RULES and len(set(candidate.claim_ids)) == 2:
                drift_id = finding_id("ATTR-DRIFT", candidate.claim_ids)
                precedence_matches.setdefault(finding.id, (drift_id, _precedence_note(candidate)))
            continue
        _, all_found = _anchored_group(candidate, index)
        reason = ONE_READING_REASON if all_found else MISSING_CLAIM_REASON
        unchallenged.append(Unchallenged(candidate.rule_id, reason, tuple(candidate.claim_ids)))
    for precedence_id, (drift_id, note) in precedence_matches.items():
        drift = findings.get(drift_id)
        precedence = findings[precedence_id]
        if drift is None or drift.verdict != precedence.verdict:
            continue
        if {value.claim_id for value in drift.values} != {value.claim_id for value in precedence.values}:
            continue
        findings[drift_id] = drift.model_copy(update={
            "prediction_at_dpr_stage": True,
            "observation_text": f"{drift.observation_text} {note}",
        })
        del findings[precedence_id]
    return list(findings.values()), unchallenged


def run(
    candidates: Iterable[Candidate],
    claims: Iterable[Claim],
    *,
    ctx: SkepticContext | None = None,
    policy: SeverityPolicy | None = None,
) -> list[Finding]:
    """Challenge each candidate; drop duplicates by stable id; never raise on a bad candidate."""
    return run_detailed(candidates, claims, ctx=ctx, policy=policy)[0]
