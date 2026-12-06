"""Generate deterministic, contract-valid synthetic workbench fixtures."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from itertools import product
from pathlib import Path

from contracts.models import (
    Anchor,
    Basis,
    Claim,
    CoverageRecord,
    CoverageResponse,
    EmptyState,
    EvidenceCell,
    EvidenceCellsResponse,
    Finding,
    Mode,
    ScoreboardResponse,
    Severity,
    SheetLocation,
    Verdict,
)
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "ui" / "src" / "fixtures"
CONTRACT_FIXTURE = ROOT / "contracts" / "fixtures" / "findings.synthetic.json"


def _anchor() -> Anchor:
    return Anchor(
        doc_id="SYN-DOC-SCHEDULE",
        revision="SYN-REV-1",
        location=SheetLocation(sheet="SYN-SHEET", cell="B2"),
        extractor="synthetic-fixture",
        confidence=1,
    )


def _finding_fixtures() -> dict[str, Finding]:
    contract_fixture = json.loads(CONTRACT_FIXTURE.read_text(encoding="utf-8-sig"))
    seed = Finding.model_validate(contract_fixture["findings"][0])
    fixtures: dict[str, Finding] = {}
    for index, (verdict, severity) in enumerate(product(Verdict, Severity), start=1):
        payload = seed.model_dump(mode="json")
        finding_id = f"SYN-UI-FINDING-{index:02d}"
        values = payload["values"]
        claim_ids = [f"{finding_id}-CLAIM-A", f"{finding_id}-CLAIM-B"]
        for value, claim_id in zip(values, claim_ids, strict=True):
            value["claim_id"] = claim_id
        if verdict == Verdict.VERIFIED:
            values[1]["literal"] = values[0]["literal"]
            values[1]["normalized_decimal"] = values[0]["normalized_decimal"]
            values[1]["unit"] = values[0]["unit"]
            for refutation in payload["refutations"]:
                refutation["outcome"] = "CLEARED"
                refutation["note"] = "Synthetic refutation check cleared."
        elif verdict == Verdict.LEGITIMATE_DIFFERENCE:
            payload["refutations"][0]["outcome"] = "RECLASSIFIED"
            payload["refutations"][0]["note"] = (
                "Synthetic basis difference explains the source readings."
            )
        payload.update(
            id=finding_id,
            rule_id=f"SYN-UI-RULE-{index:02d}",
            family=f"SYN-UI-FAMILY-{index:02d}",
            verdict=verdict.value,
            severity=severity.value,
            observation_text="Synthetic source readings are shown side by side for review.",
            mode=Mode.SYNTHETIC.value,
        )
        key = f"finding-{verdict.value.lower()}-{severity.value.lower()}.json"
        fixtures[key] = Finding.model_validate(payload)
    return fixtures


def _finding_claim_fixtures(findings: dict[str, Finding]) -> dict[str, Claim]:
    fixtures: dict[str, Claim] = {}
    for finding in findings.values():
        for index, (value, anchor) in enumerate(
            zip(finding.values, finding.evidence_pair, strict=True)
        ):
            claim_id = value.claim_id
            fixtures[f"claim-{claim_id.lower()}.json"] = Claim(
                id=claim_id,
                entity_type="ROAD_SEGMENT",
                entity_key=f"SYN-ROAD-SEGMENT-{finding.id[-2:]}",
                attribute="carriageway_width"
                if value.normalized_decimal is not None
                else "surface_type",
                literal=value.literal,
                value_decimal=value.normalized_decimal,
                value_text=value.literal if value.normalized_decimal is None else None,
                unit=value.unit,
                basis=(
                    Basis.DESIGN
                    if finding.verdict == Verdict.LEGITIMATE_DIFFERENCE and index == 1
                    else Basis.EXISTING
                ),
                anchor=anchor,
            )
    return fixtures


def _claim_fixtures() -> dict[str, Claim]:
    return {
        "claim-decimal.json": Claim(
            id="SYN-UI-CLAIM-DECIMAL",
            entity_type="ROAD_SEGMENT",
            entity_key="SYN-ROAD-SEGMENT-01",
            attribute="carriageway_width",
            literal="1.25 m",
            value_decimal=Decimal("1.25"),
            unit="m",
            chainage_m=Decimal("1000.00"),
            basis=Basis.EXISTING,
            anchor=_anchor(),
        ),
        "claim-text.json": Claim(
            id="SYN-UI-CLAIM-TEXT",
            entity_type="ROAD_SEGMENT",
            entity_key="SYN-ROAD-SEGMENT-01",
            attribute="surface_type",
            literal="synthetic paved surface",
            value_text="synthetic paved surface",
            basis=Basis.EXISTING,
            anchor=_anchor(),
        ),
        "claim-nil.json": Claim(
            id="SYN-UI-CLAIM-NIL",
            entity_type="ROAD_SEGMENT",
            entity_key="SYN-ROAD-SEGMENT-01",
            attribute="surface_type",
            literal="NIL",
            empty_state=EmptyState.NIL,
            basis=Basis.EXISTING,
            anchor=_anchor(),
        ),
        "claim-unreadable.json": Claim(
            id="SYN-UI-CLAIM-UNREADABLE",
            entity_type="ROAD_SEGMENT",
            entity_key="SYN-ROAD-SEGMENT-01",
            attribute="surface_type",
            literal="unreadable synthetic value",
            empty_state=EmptyState.UNREADABLE,
            basis=Basis.EXISTING,
            anchor=_anchor(),
        ),
    }


def _evidence_fixtures() -> dict[str, EvidenceCellsResponse]:
    sheet_anchor = _anchor()
    return {
        "evidence-sheet.json": EvidenceCellsResponse(
            mode=Mode.SYNTHETIC,
            anchor=sheet_anchor,
            cells=[EvidenceCell(cell="B2", literal="1.25 m", formula="=B1+0.25")],
        ),
    }


def _coverage_fixtures() -> dict[str, CoverageResponse]:
    return {
        "coverage-complete.json": CoverageResponse(
            mode=Mode.SYNTHETIC,
            records=[
                CoverageRecord(
                    rule_id="SYN-UI-RULE-COMPLETE",
                    eligible=10,
                    checked=10,
                    unassessed=0,
                    reviewed=0,
                )
            ],
        ),
        "coverage-partial.json": CoverageResponse(
            mode=Mode.SYNTHETIC,
            records=[
                CoverageRecord(
                    rule_id="SYN-UI-RULE-PARTIAL",
                    eligible=10,
                    checked=8,
                    unassessed=2,
                    reviewed=0,
                    unreadable_pages=[3],
                )
            ],
        ),
    }


def _scoreboard_fixtures() -> dict[str, ScoreboardResponse]:
    return {
        "scoreboard-not-run.json": ScoreboardResponse(
            mode=Mode.SYNTHETIC,
            run_id=None,
            accuracy=None,
            coverage=[],
        ),
        "scoreboard-unscored-run.json": ScoreboardResponse(
            mode=Mode.SYNTHETIC,
            run_id="SYN-UI-RUN-01",
            accuracy=None,
            coverage=[
                CoverageRecord(
                    rule_id="SYN-UI-RULE-01",
                    eligible=10,
                    checked=8,
                    unassessed=2,
                    reviewed=0,
                    unreadable_pages=[3],
                )
            ],
        ),
    }


def build_fixtures() -> dict[str, BaseModel]:
    fixtures: dict[str, BaseModel] = {}
    findings = _finding_fixtures()
    for group in (
        findings,
        _finding_claim_fixtures(findings),
        _claim_fixtures(),
        _evidence_fixtures(),
        _coverage_fixtures(),
        _scoreboard_fixtures(),
    ):
        fixtures.update(group)
    return fixtures


def _render_index(filenames: list[str]) -> str:
    imports: list[str] = []
    entries: list[str] = []
    for index, filename in enumerate(filenames):
        symbol = f"fixture{index:02d}"
        kind = filename.split("-", maxsplit=1)[0]
        name = filename.removesuffix(".json")
        imports.append(f"import {symbol} from './{filename}';")
        entries.append(
            f"  {{ mode: 'SYNTHETIC', kind: '{kind}', name: '{name}', payload: {symbol}.payload }},"
        )
    return "\n".join(
        [
            "// Generated by tools/make_ui_fixtures.py; do not edit.",
            *imports,
            "",
            "export const UI_FIXTURES = [",
            *entries,
            "] as const;",
            "",
            "export type UiFixture = (typeof UI_FIXTURES)[number];",
            "export type UiFixtureKind = UiFixture['kind'];",
            "",
        ]
    )


def render_files() -> dict[str, str]:
    fixtures = build_fixtures()
    rendered = {
        name: (
            json.dumps(
                {"mode": Mode.SYNTHETIC.value, "payload": model.model_dump(mode="json")},
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
        for name, model in sorted(fixtures.items())
    }
    rendered["index.ts"] = _render_index(sorted(fixtures))
    return rendered


def generate_fixtures(output_dir: Path = FIXTURE_DIR) -> None:
    rendered = render_files()
    output_dir.mkdir(parents=True, exist_ok=True)
    expected_names = set(rendered)
    for path in output_dir.glob("*.json"):
        if path.name not in expected_names:
            path.unlink()
    for name, contents in rendered.items():
        (output_dir / name).write_text(contents, encoding="utf-8", newline="\n")


def check_fixtures(output_dir: Path = FIXTURE_DIR) -> bool:
    expected = render_files()
    actual_names = (
        {
            path.name
            for path in output_dir.iterdir()
            if path.suffix == ".json" or path.name == "index.ts"
        }
        if output_dir.exists()
        else set()
    )
    if actual_names != set(expected):
        return False
    return all(
        (output_dir / name).read_text(encoding="utf-8") == contents
        for name, contents in expected.items()
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if args.check:
        if not check_fixtures():
            print("UI fixtures are stale; run python tools/make_ui_fixtures.py")
            return 1
        print("UI fixtures are current")
        return 0

    generate_fixtures()
    print(f"Generated {len(build_fixtures())} synthetic UI fixtures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
