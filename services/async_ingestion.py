import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from enrichment.policy_loader import load_policy
from risk_engine.engine import evaluate_service_risk
from services.ingestion_service import ingest_cbom


@dataclass
class AsyncIngestionJob:
    job_id: str
    status: str
    service_id: int | None = None
    findings_created: int | None = None
    error: str | None = None


class InMemoryIngestionQueue:
    """Queue-ready abstraction with in-memory executor for now."""

    def __init__(self):
        self._jobs: dict[str, AsyncIngestionJob] = {}
        self._lock = threading.Lock()

    def enqueue(self, task: Callable[[], tuple[int, int]]) -> AsyncIngestionJob:
        job = AsyncIngestionJob(job_id=str(uuid.uuid4()), status="queued")
        with self._lock:
            self._jobs[job.job_id] = job

        def _run() -> None:
            with self._lock:
                self._jobs[job.job_id].status = "running"
            try:
                service_id, findings_created = task()
                with self._lock:
                    self._jobs[job.job_id].status = "completed"
                    self._jobs[job.job_id].service_id = service_id
                    self._jobs[job.job_id].findings_created = findings_created
            except Exception as exc:  # noqa: BLE001
                with self._lock:
                    self._jobs[job.job_id].status = "failed"
                    self._jobs[job.job_id].error = str(exc)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        return job

    def get(self, job_id: str) -> AsyncIngestionJob | None:
        with self._lock:
            return self._jobs.get(job_id)


queue = InMemoryIngestionQueue()


def build_ingestion_task(*, db_factory: Callable[[], Session], payload, fmt: str, policy_path: str) -> Callable[[], tuple[int, int]]:
    def _task() -> tuple[int, int]:
        db = db_factory()
        try:
            service = ingest_cbom(db, payload, fmt)
            db.refresh(service, attribute_names=["endpoints", "libraries", "keys_certs"])
            for ep in service.endpoints:
                db.refresh(ep, attribute_names=["protocols"])
            policy = load_policy(policy_path)
            findings = evaluate_service_risk(db, service, policy)
            return service.id, len(findings)
        finally:
            db.close()

    return _task
