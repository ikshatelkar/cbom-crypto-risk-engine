from datetime import datetime

from pydantic import BaseModel


class FindingOut(BaseModel):
    finding_id: str
    service_id: int
    severity: str
    evidence: dict
    policy_reference: str
    remediation: str
    score: float
    priority_band: str
    created_at: datetime

    model_config = {"from_attributes": True}
