"""Interval index over chainage ranges.

A small in-memory structure that lets engines ask "which intervals overlap this
point/range" in logarithmic time instead of scanning every claim. Used by the
blocked comparison strategy (U-6-01): group by (entity, attribute, basis), then
compare only inside each group.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Interval:
    start: Decimal
    end: Decimal
    key: str


class IntervalIndex:
    def __init__(self, intervals: list[Interval] | None = None) -> None:
        self._intervals = list(intervals or [])
        self._intervals.sort(key=lambda item: (item.start, item.end))
        self._starts = [item.start for item in self._intervals]

    def overlapping(self, point: Decimal) -> list[Interval]:
        # intervals with start <= point <= end
        out = []
        for item in self._intervals:
            if item.start <= point <= item.end:
                out.append(item)
        return out

    def in_range(self, lo: Decimal, hi: Decimal) -> list[Interval]:
        idx = bisect_left(self._starts, lo)
        out = []
        for item in self._intervals[idx:]:
            if item.start > hi:
                break
            if item.end >= lo:
                out.append(item)
        return out

    def __len__(self) -> int:
        return len(self._intervals)
