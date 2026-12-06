"""Job registry for the API: the demo's timed stub and the real workspace jobs.

Demo jobs (``accept``) keep the timed stub of the demo workspace: QUEUED, RUNNING, COMPLETED.
Workspace jobs (``start``) run real work on a background thread and report what it is doing.
A job ends COMPLETED or FAILED; a FAILED job carries the error code and the reason. Nothing is
reported as complete before the work has returned.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field

from contracts.models import ApiError, JobAccepted, JobProgress, JobResponse, Mode

from roadster.workspace.errors import WorkspaceError

QUEUED_SECONDS = 0.4
RUNNING_SECONDS = 1.2
LOG = logging.getLogger("roadster.jobs")

Reporter = Callable[[str, float], None]
Work = Callable[[Reporter], None]
Done = Callable[[JobResponse], None]


@dataclass
class Job:
    job_id: str
    stage: str
    mode: Mode
    created_at: float = field(default_factory=time.monotonic)
    forced: JobResponse | None = None
    owner: str | None = None
    real: bool = False
    status: str = "QUEUED"
    progress_stage: str = ""
    percent: float = 0.0
    error: ApiError | None = None


class JobRegistry:
    """Accepts demo stubs and real workspace jobs, and reports their progress."""

    def __init__(self, *, clock=time.monotonic) -> None:
        self._clock = clock
        self._jobs: dict[str, Job] = {}
        self._active: dict[str, str] = {}
        self._lock = threading.Lock()

    def accept(self, stage: str, mode: Mode) -> JobAccepted:
        """A demo job: accepted and reported on a fixed clock, nothing executes."""
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        with self._lock:
            self._jobs[job_id] = Job(job_id=job_id, stage=stage, mode=mode)
        return JobAccepted(job_id=job_id, status="QUEUED", mode=mode)

    def start(
        self,
        stage: str,
        mode: Mode,
        work: Work,
        *,
        owner: str,
        on_done: Done | None = None,
    ) -> JobAccepted:
        """Run ``work`` on a background thread for one workspace; one job per workspace at a time."""
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        job = Job(job_id=job_id, stage=stage, mode=mode, owner=owner, real=True)
        with self._lock:
            self._jobs[job_id] = job
            self._active[owner] = job_id
        thread = threading.Thread(
            target=self._execute,
            args=(job_id, work, on_done),
            name=f"roadster-{stage}-{job_id}",
            daemon=True,
        )
        thread.start()
        return JobAccepted(job_id=job_id, status="QUEUED", mode=mode)

    def fail_now(
        self, stage: str, mode: Mode, error: ApiError, *, owner: str | None = None
    ) -> JobAccepted:
        """A job refused before any work could start, reported FAILED with its reason."""
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        job = Job(
            job_id=job_id,
            stage=stage,
            mode=mode,
            owner=owner,
            real=True,
            status="FAILED",
            progress_stage=stage,
            error=error,
        )
        with self._lock:
            self._jobs[job_id] = job
        return JobAccepted(job_id=job_id, status="QUEUED", mode=mode)

    def active(self, owner: str) -> str | None:
        with self._lock:
            return self._active.get(owner)

    def get(self, job_id: str) -> JobResponse | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            if job.real:
                return JobResponse(
                    job_id=job.job_id,
                    status=job.status,  # type: ignore[arg-type]
                    mode=job.mode,
                    progress=JobProgress(stage=job.progress_stage or job.stage, percent=job.percent),
                    error=job.error,
                )
        return self._stub(job)

    def _stub(self, job: Job) -> JobResponse:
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
        with self._lock:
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

    def _execute(self, job_id: str, work: Work, on_done: Done | None) -> None:
        self._update(job_id, status="RUNNING")

        def report(stage: str, percent: float) -> None:
            self._update(job_id, progress_stage=stage, percent=round(percent, 1))

        try:
            work(report)
            self._update(job_id, status="COMPLETED", progress_stage="done", percent=100.0)
        except WorkspaceError as exc:
            self._update(job_id, status="FAILED", error=ApiError(code=exc.code, message=exc.message))
        except Exception as exc:
            stage = self._stage_of(job_id)
            self._update(
                job_id,
                status="FAILED",
                error=ApiError(
                    code=f"{stage.upper()}_FAILED",
                    message=f"the {stage} stopped unexpectedly ({type(exc).__name__}); "
                    "nothing from it was kept",
                ),
            )
            LOG.error("job %s failed during %s (%s)", job_id, stage, type(exc).__name__)
        finally:
            response = self.get(job_id)
            with self._lock:
                job = self._jobs.get(job_id)
                if job is not None and job.owner is not None and self._active.get(job.owner) == job_id:
                    del self._active[job.owner]
            if on_done is not None and response is not None:
                try:
                    on_done(response)
                except OSError:
                    LOG.error("job %s could not record its outcome", job_id)

    def _stage_of(self, job_id: str) -> str:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.stage if job is not None else "job"

    def _update(self, job_id: str, **changes: object) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            for name, value in changes.items():
                setattr(job, name, value)
