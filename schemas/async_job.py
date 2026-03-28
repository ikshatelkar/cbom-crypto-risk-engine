from pydantic import BaseModel


class AsyncUploadResponse(BaseModel):
    job_id: str
    status: str


class AsyncJobStatus(BaseModel):
    job_id: str
    status: str
    service_id: int | None = None
    findings_created: int | None = None
    error: str | None = None
