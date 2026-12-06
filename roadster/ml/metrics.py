"""Calibration metrics shared by the skeptic calibrator and the accuracy card (L3B)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class ReliabilityBin:
    lower: float
    upper: float
    count: int
    mean_predicted: float | None
    observed_rate: float | None


def _check(probs: Sequence[float], labels: Sequence[int]) -> None:
    if len(probs) != len(labels) or not probs:
        raise ValueError("probs and labels must be non-empty and of equal length")
    if any(not 0.0 <= p <= 1.0 for p in probs):
        raise ValueError("probabilities must lie in [0, 1]")
    if any(y not in (0, 1) for y in labels):
        raise ValueError("labels must be 0 or 1")


def brier_score(probs: Sequence[float], labels: Sequence[int]) -> float:
    _check(probs, labels)
    return sum((p - y) ** 2 for p, y in zip(probs, labels, strict=True)) / len(probs)


def reliability_bins(
    probs: Sequence[float], labels: Sequence[int], n_bins: int = 10
) -> list[ReliabilityBin]:
    _check(probs, labels)
    if n_bins < 1:
        raise ValueError("n_bins must be at least 1")
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(n_bins)]
    for p, y in zip(probs, labels, strict=True):
        buckets[min(int(p * n_bins), n_bins - 1)].append((p, y))
    bins: list[ReliabilityBin] = []
    for index, items in enumerate(buckets):
        mean_predicted = sum(p for p, _ in items) / len(items) if items else None
        observed = sum(y for _, y in items) / len(items) if items else None
        bins.append(
            ReliabilityBin(
                lower=index / n_bins,
                upper=(index + 1) / n_bins,
                count=len(items),
                mean_predicted=mean_predicted,
                observed_rate=observed,
            )
        )
    return bins


def expected_calibration_error(
    probs: Sequence[float], labels: Sequence[int], n_bins: int = 10
) -> float:
    bins = reliability_bins(probs, labels, n_bins)
    total = len(probs)
    return sum(
        b.count / total * abs((b.observed_rate or 0.0) - (b.mean_predicted or 0.0))
        for b in bins
        if b.count
    )
