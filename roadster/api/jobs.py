"""In-memory job stubs for the P1 API.

No ingestion or engine work runs in this phase: a job is accepted, reported, and walks
through QUEUED → RUNNING → COMPLETED on a short deterministic clock so the workbench can
show progress without pretending real work happened. A real runner replaces this registry
in a later phase; the C3 contract does not change.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field

from contracts.models import ApiError, JobAccepted, JobProgress, JobResponse, Mode

QUEUED_SECONDS = 0.4
RUNNING_SECONDS = 1.2


@dataclass
class Job:
    job_id: str
    stage: str
    mode: Mode
    created_at: float = field(default_factory=time.monotonic)
    forced: JobResponse | None = None


class JobRegistry:
    """Accepts job stubs and reports their progress; nothing is executed."""

    def __init__(self, *, clock=time.monotonic) -> None:
        self._clock = clock
        self._jobs: dict[str, Job] = {}

    def accept(self, stage: str, mode: Mode) -> JobAccepted:
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        self._jobs[job_id] = Job(job_id=job_id, stage=stage, mode=mode)
        return JobAccepted(job_id=job_id, status="QUEUED", mode=mode)

    def get(self, job_id: str) -> JobResponse | None:
        job = self._jobs.get(job_id)
        if job is None:
            return None
        if job.forced is not None:
            return job.forced
        elapsed = self._clock() - job.created_at
        if elapsed < QUEUED_SECONDS:
            status, percent, stage = "QUEUED", 0.0, job.stage
        elif elapsed < QUEUED_SECONDS + RUNNING_SECONDS:
            ratio = (elapsed - QUEUED_SECONDS) / RUNNING_SECONDS
            status, percent, stage = "RUNNING", round(5.0 + ratio * 90.0, 1), job.stage
        else:
            status, percent, stage = "COMPLETED", 100.0, "done"
        return JobResponse(
            job_id=job.job_id,
            status=status,  # type: ignore[arg-type]
            mode=job.mode,
            progress=JobProgress(stage=stage, percent=percent),
        )

    def fail(self, job_id: str, error: ApiError) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            return
        job.forced = JobResponse(
            job_id=job_id,
            status="FAILED",
            mode=job.mode,
            progress=JobProgress(stage=job.stage, percent=0.0),
            error=error,
        )
