import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from roadster.assure.mapping import families_of
from roadster.extract.isolation import extract_pdf_isolated
from roadster.pipeline.extract import ingest, read_manifest

package = Path("fixtures/synthetic/seed-0")
documents = ingest(package, read_manifest(package))
tables = {}
by_row: dict[tuple[str, int, int, int], list[str]] = {}
for document in documents:
    if document.id in {"SCH_B", "REPORT", "SCH_D"}:
        assert document.status == "OK"
        result = extract_pdf_isolated(document.path)
        assert result.error is None
        for page in result.pages:
            for table in page.tables:
                for cell in table.cells:
                    tables[(document.id, page.number, tuple(round(v, 3) for v in cell.bbox))] = (
                        cell.text, cell.row, cell.column
                    )
                    by_row.setdefault((document.id, page.number, cell.row, cell.column), []).append(cell.text)

claims = {c["id"]: c for c in json.loads(Path("artifacts/e2e/claims.json").read_text())["claims"]}
findings = json.loads(Path("artifacts/e2e/findings.json").read_text())["findings"]
raised = [f for f in findings if f["verdict"] in {"CONFLICT", "NON_COMPLIANT"}]

def source(claim):
    loc = claim["anchor"]["location"]
    key = (claim["anchor"]["doc_id"], loc["page"], tuple(round(x, 3) for x in loc["bbox"]))
    return tables.get(key)

def chain(text):
    match = re.search(r"(?<!\d)(\d+)\+(\d{3}(?:\.\d+)?)(?!\d)", text)
    if match is None:
        raise ValueError(text)
    km, m = match.groups()
    return Decimal(km) * 1000 + Decimal(m)

out = []
for f in raised:
    rule = f["rule_id"]
    refs = [claims[v["claim_id"]] for v in f["values"] if v["claim_id"] in claims]
    decision = "INCONCLUSIVE"
    reason = "0"
    if rule == "CHAIN-NON-MONOTONIC" and len(refs) == 2:
        a, b = [source(c) for c in refs]
        if a and b and a[2] == b[2] == 3 and refs[0]["anchor"]["doc_id"] == refs[1]["anchor"]["doc_id"] and refs[0]["anchor"]["location"]["page"] == refs[1]["anchor"]["location"]["page"]:
            # Actual source order is increasing row number, not engine order.
            first, second = sorted((a, b), key=lambda x: x[1])
            v1, v2 = chain(first[0]), chain(second[0])
            decision = "VALID" if second[1] == first[1] + 1 and v2 < v1 else "INVALID"
            reason = f"R{first[1]}C3 {v1} R{second[1]}C3 {v2}"
    elif rule in {"CONS-CHAINAGE-MISMATCH", "CONS-COUNT-MISMATCH", "CONS-EDITION-MISMATCH"} and len(refs) == 2:
        a, b = [source(c) for c in refs]
        if a and b:
            different = a[0] != b[0]
            decision = "VALID" if different else "INVALID"
            if different and rule in {"CONS-COUNT-MISMATCH", "CONS-EDITION-MISMATCH"}:
                peer_rule = {"CONS-COUNT-MISMATCH": "COUNT-MISMATCH", "CONS-EDITION-MISMATCH": "EDITION-CITATION"}[rule]
                peers = [p for p in raised if p["rule_id"] == peer_rule]
                if any({v["claim_id"] for v in p["values"]} == {v["claim_id"] for v in f["values"]} for p in peers):
                    decision = "DUPLICATE"
            reason = f"R{a[1]}C{a[2]} R{b[1]}C{b[2]}"
    elif rule == "CHAIN-OUTSIDE-LIMITS":
        raw = [v[0] for (doc, page, box), v in tables.items() if doc == "SCH_B" and page == 2 and v[1:] == (12, 3)]
        limit = [v[0] for (doc, page, box), v in tables.items() if doc == "SCH_B" and page == 1 and v[1:] == (3, 1) and box[0] == 182]
        if len(raw) == len(limit) == 1 and any(p["rule_id"] == "CHAINAGE-LIMITS" and {v["claim_id"] for v in p["values"]} == {v["claim_id"] for v in f["values"]} for p in raised):
            endpoints = limit[0].split(" to ")
            if len(endpoints) == 2 and not chain(endpoints[0]) <= chain(raw[0]) <= chain(endpoints[1]):
                decision = "DUPLICATE"
                reason = "P2R12C3 P1R3C1"
    elif rule == "ARITH-DERIVED-LENGTH":
        length = [v[0] for (doc, page, box), v in tables.items() if doc == "REPORT" and page == 3 and v[1:] == (0, 1) and box[0] == 222]
        limit = [v[0] for (doc, page, box), v in tables.items() if doc == "SCH_B" and page == 1 and v[1:] == (3, 1) and box[0] == 182]
        if len(length) == len(limit) == 1:
            endpoints = limit[0].split(" to ")
            if (len(endpoints) == 2 and Decimal(length[0]) != (chain(endpoints[1]) - chain(endpoints[0])) / 1000
                and any(p["rule_id"] == "D20-DERIVATION" for p in raised)):
                decision = "DUPLICATE"
                reason = "P3R0C1 P1R3C1"
    out.append({"finding_id": f["id"], "rule_id": rule, "decision": decision, "reason": reason})

assert len(out) == len(raised) == len({x["finding_id"] for x in out})
Path("artifacts/assure/adjudication.json").write_text(
    "[\n" + ",\n".join("  " + json.dumps(row) for row in out) + "\n]\n"
)
print(Counter(x["decision"] for x in out))
print("mapped", Counter(x["decision"] for x, f in zip(out, raised, strict=True) if families_of(f)[0] is not None))
print("advisory", Counter((x["rule_id"], x["decision"]) for x, f in zip(out, raised, strict=True) if families_of(f)[0] is None))
