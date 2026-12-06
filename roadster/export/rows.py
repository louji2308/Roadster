"""Synthetic export rows. Real rows come from the ledger once a run is recorded."""

from __future__ import annotations

MACHINE_LINE = "MACHINE-GENERATED — FOR OFFICER REVIEW"
MODE = "SYNTHETIC"

SYNTHETIC_FINDINGS: list[dict[str, str]] = [
    {
        "finding_id": "SYN-F-0001",
        "rule_id": "SYN-UI-RULE-01",
        "severity": "MAJOR",
        "verdict": "NON_COMPLIANT",
        "chainage": "1+250",
        "summary": "Schedule B states one value; Chapter 6 states another.",
        "review_mark": "OPEN",
    },
    {
        "finding_id": "SYN-F-0002",
        "rule_id": "SYN-UI-RULE-02",
        "severity": "CRITICAL",
        "verdict": "CONFLICT",
        "chainage": "4+800",
        "summary": "Quantity multiplied by rate does not equal the stated amount.",
        "review_mark": "CONFIRMED",
    },
    {
        "finding_id": "SYN-F-0003",
        "rule_id": "SYN-UI-RULE-03",
        "severity": "MINOR",
        "verdict": "INCONCLUSIVE",
        "chainage": "7+300",
        "summary": "Numeral and words disagree; the precedence order is ambiguous.",
        "review_mark": "FOLLOW_UP",
    },
]

FINDING_HEADERS = [
    "finding_id",
    "rule_id",
    "severity",
    "verdict",
    "chainage",
    "summary",
    "review_mark",
]
