"""Officer-verified precision for one run, computed only from recorded review actions.

A finding is reviewed when the officer has saved any review status other than OPEN for it. The
workbench counts reviewed findings the same way, so both screens show one number.

Precision is confirmed / (confirmed + not useful) over the run's reviewed findings. Only the
CONFIRMED and NOT_USEFUL statuses enter the denominator. OPEN findings are not counted, and
RESOLVED and FOLLOW_UP reviews are excluded from the denominator as well, because neither says
whether the finding was right. With no counted review the precision is "none yet", never a number.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from contracts.models import Review, ReviewStatus

from roadster.metrics.wilson import wilson_interval

NONE_YET = "none yet"
METHOD = "officer-verified precision, Wilson 95% interval"


@dataclass(frozen=True)
class Precision:
    confirmed: int
    not_useful: int
    precision: float | None
    interval: tuple[float, float] | None
    # Findings with any saved review status other than OPEN, whether or not it enters the precision.
    reviewed: int = 0

    @property
    def counted(self) -> int:
        return self.confirmed + self.not_useful

    def to_payload(self) -> dict[str, Any]:
        return {
            "method": METHOD,
            "reviewed": self.reviewed,
            "confirmed": self.confirmed,
            "not_useful": self.not_useful,
            "precision": NONE_YET if self.precision is None else self.precision,
            "interval": None if self.interval is None else list(self.interval),
        }


def precision_label(result: Precision) -> str:
    if result.precision is None:
        return NONE_YET
    percent = Decimal(result.confirmed) * 100 / Decimal(result.counted)
    return f"{percent.quantize(Decimal(1), rounding=ROUND_HALF_UP)}%"


def run_precision(finding_ids: Iterable[str], reviews: Mapping[str, Review]) -> Precision:
    confirmed = 0
    not_useful = 0
    reviewed = 0
    for finding_id in finding_ids:
        review = reviews.get(finding_id)
        if review is None or review.status is ReviewStatus.OPEN:
            continue
        reviewed += 1
        if review.status is ReviewStatus.CONFIRMED:
            confirmed += 1
        elif review.status is ReviewStatus.NOT_USEFUL:
            not_useful += 1
    counted = confirmed + not_useful
    if counted == 0:
        return Precision(
            confirmed=0, not_useful=0, precision=None, interval=None, reviewed=reviewed
        )
    return Precision(
        confirmed=confirmed,
        not_useful=not_useful,
        precision=confirmed / counted,
        interval=wilson_interval(confirmed, counted),
        reviewed=reviewed,
    )
