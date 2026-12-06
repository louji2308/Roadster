"""Additional evidence-based cross-document candidates."""

from collections import defaultdict

from contracts.models import Basis, Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

from roadster.engines.arithmetic import q2, words_to_amount


def _candidate(rule: str, claims: list[Claim], mode: Mode) -> Candidate:
    return Candidate(
        rule_id=rule, family="extra_b", claim_ids=[c.id for c in claims],
        reason_code=rule, mode=mode,
    )


@register_engine("extra_b", ("extra_b",))
class ExtraB:
    def run(self, ctx: RunContext) -> list[Candidate]:
        mode = getattr(ctx, "mode", Mode.SYNTHETIC)
        types = getattr(ctx, "document_types", {})
        claims = tuple(ctx.claims)
        out: list[Candidate] = []
        rows: dict[tuple[str, str], dict[str, Claim]] = defaultdict(dict)
        for claim in claims:
            rows[(claim.anchor.doc_id, claim.entity_key)][claim.attribute] = claim
        for row in rows.values():
            words, figures = row.get("cost_in_words"), row.get("cost_in_figures")
            if words and figures and words.value_text and figures.value_decimal is not None:
                amount = words_to_amount(words.value_text)
                if amount is not None and q2(amount) != q2(figures.value_decimal):
                    out.append(_candidate("PREC-NUMERAL-WORDS", [words, figures], mode))

        existing: dict[str, list[Claim]] = defaultdict(list)
        report: dict[str, list[Claim]] = defaultdict(list)
        schedule: dict[str, list[Claim]] = defaultdict(list)
        for claim in claims:
            kind = types.get(claim.anchor.doc_id)
            if (claim.entity_type != "STRUCTURE" or claim.attribute != "chainage"
                    or claim.chainage_m is None):
                continue
            if kind == "SCHEDULE_A" and claim.basis == Basis.EXISTING:
                existing[claim.entity_key].append(claim)
            elif kind == "SCHEDULE_B" and claim.basis == Basis.DESIGN:
                schedule[claim.entity_key].append(claim)
            elif kind == "REPORT" and claim.basis == Basis.DESIGN:
                report[claim.entity_key].append(claim)
        for key in sorted(existing.keys() & report.keys() & schedule.keys()):
            for left in existing[key]:
                for right in report[key]:
                    if (left.chainage_m == right.chainage_m
                            and any(c.chainage_m != left.chainage_m for c in schedule[key])):
                        out.append(_candidate("BASIS-MIX", [left, right], mode))
        if schedule and report:
            for key in sorted(schedule.keys() - report.keys()):
                out.append(_candidate("STRUCTURE-MISSING", [schedule[key][0]], mode))
            for key in sorted(report.keys() - schedule.keys()):
                out.append(_candidate("STRUCTURE-EXTRA", [report[key][0]], mode))
        return out


engine = ExtraB()
