"""Sample-aware interval coverage engine (D18). Emits candidates only."""

from roadster.engines.interval.engine import IntervalCoverageEngine

engine = IntervalCoverageEngine()

__all__ = ["IntervalCoverageEngine", "engine"]
