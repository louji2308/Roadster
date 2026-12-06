"""End-to-end pipeline glue: ingest, extract, ledger, engines and skeptic, resumable by hash."""

from __future__ import annotations

from roadster.pipeline.run import RunResult, run_pipeline

__all__ = ["RunResult", "run_pipeline"]
