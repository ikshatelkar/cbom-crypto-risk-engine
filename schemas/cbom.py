from typing import Any

from pydantic import BaseModel, Field


class CBOMUploadRequest(BaseModel):
    cbom: dict[str, Any] | str
    format: str = Field(default="json", pattern="^(json|yaml)$")


class CBOMUploadResponse(BaseModel):
    service_id: int
    service_name: str
    findings_created: int
