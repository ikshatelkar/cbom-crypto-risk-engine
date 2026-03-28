from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.entities import Algorithm, Endpoint, Finding, KeyCert, Library, Protocol, Service

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4}


def list_findings(db: Session) -> list[Finding]:
    return list(db.scalars(select(Finding).order_by(Finding.created_at.desc())))


def get_finding(db: Session, finding_id: str) -> Finding | None:
    return db.scalar(select(Finding).where(Finding.finding_id == finding_id))


def get_service_risk(db: Session, service_id: int) -> dict:
    rows = db.execute(
        select(
            func.count(Finding.id),
            func.coalesce(func.sum(Finding.score), 0.0),
        ).where(Finding.service_id == service_id)
    ).one()
    bands = list(db.scalars(select(Finding.priority_band).where(Finding.service_id == service_id)))
    highest_priority_band = min(
        bands,
        key=lambda b: PRIORITY_ORDER.get(b, PRIORITY_ORDER["P4"]),
        default="P4",
    )
    return {
        "service_id": service_id,
        "findings_count": int(rows[0] or 0),
        "total_risk_score": float(rows[1] or 0.0),
        "highest_priority_band": highest_priority_band,
    }


def get_service_ingestion_summary(db: Session, service_id: int) -> dict | None:
    service = db.scalar(select(Service).where(Service.id == service_id))
    if not service:
        return None

    endpoint_count = db.scalar(select(func.count(Endpoint.id)).where(Endpoint.service_id == service_id)) or 0
    library_count = db.scalar(select(func.count(Library.id)).where(Library.service_id == service_id)) or 0
    algorithm_count = db.scalar(select(func.count(Algorithm.id)).where(Algorithm.service_id == service_id)) or 0
    key_cert_count = db.scalar(select(func.count(KeyCert.id)).where(KeyCert.service_id == service_id)) or 0
    finding_count = db.scalar(select(func.count(Finding.id)).where(Finding.service_id == service_id)) or 0
    protocol_count = (
        db.scalar(
            select(func.count(Protocol.id))
            .select_from(Protocol)
            .join(Endpoint, Protocol.endpoint_id == Endpoint.id)
            .where(Endpoint.service_id == service_id)
        )
        or 0
    )

    return {
        "service_id": service_id,
        "service_name": service.name,
        "parsed_counts": {
            "endpoints": int(endpoint_count),
            "protocols": int(protocol_count),
            "libraries": int(library_count),
            "algorithms": int(algorithm_count),
            "keys_certs": int(key_cert_count),
        },
        "findings_count": int(finding_count),
    }


def get_service_plain_language_summary(db: Session, service_id: int) -> dict | None:
    service = db.scalar(select(Service).where(Service.id == service_id))
    if not service:
        return None

    summary = get_service_ingestion_summary(db, service_id)
    risk = get_service_risk(db, service_id)
    findings = list(
        db.scalars(select(Finding).where(Finding.service_id == service_id).order_by(Finding.score.desc()))
    )

    lines: list[str] = []
    lines.append(
        f"Service '{service.name}' has {risk['findings_count']} finding(s) with total risk score {risk['total_risk_score']} and highest priority {risk['highest_priority_band']}."
    )
    if summary:
        parsed = summary["parsed_counts"]
        lines.append(
            "The CBOM parser detected "
            f"{parsed['endpoints']} endpoint(s), {parsed['protocols']} protocol entry(ies), "
            f"{parsed['libraries']} librar(y/ies), {parsed['algorithms']} algorithm(s), and {parsed['keys_certs']} key/certificate record(s)."
        )

    if findings:
        lines.append("Top issues to address:")
        for f in findings[:3]:
            lines.append(f"- {f.severity}: {f.policy_reference}. Action: {f.remediation}")
    else:
        lines.append("No policy violations were detected from the uploaded CBOM data.")

    return {
        "service_id": service_id,
        "service_name": service.name,
        "plain_language_summary": lines,
    }


def _key_to_words(key: str) -> str:
    return key.replace("_", " ").strip()


def _value_to_text(value) -> str:
    if value is None:
        return "not provided"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def _render_cbom_node(node, prefix: str, lines: list[str]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            key_text = _key_to_words(k)
            if isinstance(v, (dict, list)):
                lines.append(f"{prefix}{key_text}:")
                _render_cbom_node(v, prefix + "  ", lines)
            else:
                lines.append(f"{prefix}{key_text}: {_value_to_text(v)}")
        return
    if isinstance(node, list):
        if not node:
            lines.append(f"{prefix}no items")
            return
        for idx, item in enumerate(node, start=1):
            lines.append(f"{prefix}item {idx}:")
            _render_cbom_node(item, prefix + "  ", lines)
        return
    lines.append(f"{prefix}{_value_to_text(node)}")


def get_service_cbom_plain_text(db: Session, service_id: int) -> dict | None:
    service = db.scalar(select(Service).where(Service.id == service_id))
    if not service:
        return None

    lines: list[str] = [f"CBOM plain-language view for service '{service.name}'."]
    _render_cbom_node(service.raw_cbom, "", lines)
    return {
        "service_id": service_id,
        "service_name": service.name,
        "cbom_plain_text": lines,
    }
