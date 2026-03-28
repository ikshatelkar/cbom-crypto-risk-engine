from sqlalchemy import select
from sqlalchemy.orm import Session

from models.entities import Finding


def generate_remediation_tickets(db: Session, service_id: int) -> list[dict]:
    findings = list(
        db.scalars(
            select(Finding).where(Finding.service_id == service_id).order_by(Finding.score.desc())
        )
    )
    tickets = []
    for finding in findings:
        if finding.priority_band in {"P0", "P1", "P2"}:
            tickets.append(
                {
                    "ticket_id": f"TIC-{finding.finding_id[:8]}",
                    "service_id": service_id,
                    "finding_id": finding.finding_id,
                    "title": f"{finding.severity} crypto risk remediation",
                    "priority": finding.priority_band,
                    "description": finding.remediation,
                    "evidence": finding.evidence,
                    "policy_reference": finding.policy_reference,
                }
            )
    return tickets
