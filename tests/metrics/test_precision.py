"""Officer-verified precision: zero, one and mixed reviews, counted from inline review actions."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from contracts.models import NotUsefulReason, Review, ReviewStatus
from roadster.metrics.precision import NONE_YET, run_precision
from roadster.metrics.wilson import wilson_interval

TS = datetime(2026, 12, 1, tzinfo=UTC)


def _review(finding_id: str, status: ReviewStatus) -> Review:
    reason = NotUsefulReason.DUPLICATE if status is ReviewStatus.NOT_USEFUL else None
    return Review(
        finding_id=finding_id, officer="OFFICER-1", status=status, reason_code=reason, ts=TS
    )


def _reviews(statuses: dict[str, ReviewStatus]) -> dict[str, Review]:
    return {finding_id: _review(finding_id, status) for finding_id, status in statuses.items()}


def test_zero_reviews_says_none_yet() -> None:
    result = run_precision(["F-1", "F-2"], {})
    assert result.precision is None
    assert result.interval is None
    assert result.counted == 0
    assert result.to_payload()["precision"] == NONE_YET
    assert result.to_payload()["interval"] is None


def test_open_resolved_and_follow_up_do_not_count() -> None:
    reviews = _reviews(
        {"F-1": ReviewStatus.OPEN, "F-2": ReviewStatus.RESOLVED, "F-3": ReviewStatus.FOLLOW_UP}
    )
    result = run_precision(["F-1", "F-2", "F-3"], reviews)
    assert result.counted == 0
    assert result.to_payload()["precision"] == NONE_YET


def test_one_confirmed_review_gives_precision_one() -> None:
    result = run_precision(["F-1"], _reviews({"F-1": ReviewStatus.CONFIRMED}))
    assert result.confirmed == 1
    assert result.not_useful == 0
    assert result.precision == 1.0
    assert result.interval == pytest.approx(wilson_interval(1, 1))
    assert result.interval is not None
    assert result.interval[0] == pytest.approx(0.2066, abs=1e-3)


def test_one_not_useful_review_gives_precision_zero() -> None:
    result = run_precision(["F-1"], _reviews({"F-1": ReviewStatus.NOT_USEFUL}))
    assert result.confirmed == 0
    assert result.not_useful == 1
    assert result.precision == 0.0
    assert result.interval == pytest.approx(wilson_interval(0, 1))


def test_mixed_reviews_count_only_confirmed_and_not_useful() -> None:
    reviews = _reviews(
        {
            "F-1": ReviewStatus.CONFIRMED,
            "F-2": ReviewStatus.CONFIRMED,
            "F-3": ReviewStatus.CONFIRMED,
            "F-4": ReviewStatus.NOT_USEFUL,
            "F-5": ReviewStatus.RESOLVED,
            "F-6": ReviewStatus.FOLLOW_UP,
            "F-7": ReviewStatus.OPEN,
        }
    )
    finding_ids = [f"F-{number}" for number in range(1, 8)] + ["F-OTHER-RUN"]
    result = run_precision(finding_ids, reviews)
    assert result.confirmed == 3
    assert result.not_useful == 1
    assert result.counted == 4
    assert result.precision == pytest.approx(0.75)
    assert result.interval == pytest.approx(wilson_interval(3, 4))
    payload = result.to_payload()
    assert payload["precision"] == pytest.approx(0.75)
    # Reviewed is any saved status except OPEN, as the workbench counts it; precision counts 4 of them.
    assert payload["reviewed"] == 6
    assert result.reviewed == 6


def test_reviews_outside_the_run_are_ignored() -> None:
    reviews = _reviews({"F-OTHER": ReviewStatus.CONFIRMED})
    result = run_precision(["F-1"], reviews)
    assert result.counted == 0
    assert result.to_payload()["precision"] == NONE_YET


def test_a_follow_up_review_is_reviewed_but_not_counted_in_precision() -> None:
    reviews = _reviews({"F-1": ReviewStatus.CONFIRMED, "F-2": ReviewStatus.FOLLOW_UP})
    result = run_precision(["F-1", "F-2"], reviews)
    assert result.reviewed == 2
    assert result.counted == 1
    assert result.to_payload()["reviewed"] == 2
