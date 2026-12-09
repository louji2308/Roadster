"""Sample-aware interval coverage engine. Emits candidates only."""

from roadster.engines.interval.engine import IntervalCoverageEngine

engine = IntervalCoverageEngine()

__all__ = ["IntervalCoverageEngine", "engine"]
