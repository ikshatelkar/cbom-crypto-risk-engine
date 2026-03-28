from sqlalchemy.orm import Session

from enrichment.cve_client import MockCVEClient
from models.entities import Finding
from risk_engine.rules import (
    cert_expiry_rule,
    hsm_storage_rule,
    rsa_key_size_rule,
    tls_version_rule,
    vulnerable_library_rule,
)
from scoring.calculator import calculate_score


def evaluate_service_risk(db: Session, service, policy: dict) -> list[Finding]:
    cve_client = MockCVEClient()
    created = []

    for endpoint in service.endpoints:
        for protocol in endpoint.protocols:
            out = tls_version_rule(service, endpoint, protocol, policy)
            if out:
                score, band = calculate_score(
                    severity=out.severity,
                    exposure=out.exposure,
                    data_sensitivity=service.data_sensitivity,
                    service_criticality=service.criticality,
                    time_factor=out.time_factor,
                )
                finding = Finding(
                    finding_id=out.finding_id,
                    service_id=service.id,
                    severity=out.severity,
                    evidence=out.evidence,
                    policy_reference=out.policy_reference,
                    remediation=out.remediation,
                    score=score,
                    priority_band=band,
                )
                db.add(finding)
                created.append(finding)

    for key_cert in service.keys_certs:
        for out in [rsa_key_size_rule(service, key_cert, policy), cert_expiry_rule(service, key_cert, policy), hsm_storage_rule(service, key_cert, policy)]:
            if out:
                score, band = calculate_score(
                    severity=out.severity,
                    exposure=out.exposure,
                    data_sensitivity=service.data_sensitivity,
                    service_criticality=service.criticality,
                    time_factor=out.time_factor,
                )
                finding = Finding(
                    finding_id=out.finding_id,
                    service_id=service.id,
                    severity=out.severity,
                    evidence=out.evidence,
                    policy_reference=out.policy_reference,
                    remediation=out.remediation,
                    score=score,
                    priority_band=band,
                )
                db.add(finding)
                created.append(finding)

    for library in service.libraries:
        out = vulnerable_library_rule(service, library, policy, cve_client)
        if out:
            score, band = calculate_score(
                severity=out.severity,
                exposure=out.exposure,
                data_sensitivity=service.data_sensitivity,
                service_criticality=service.criticality,
                time_factor=out.time_factor,
            )
            finding = Finding(
                finding_id=out.finding_id,
                service_id=service.id,
                severity=out.severity,
                evidence=out.evidence,
                policy_reference=out.policy_reference,
                remediation=out.remediation,
                score=score,
                priority_band=band,
            )
            db.add(finding)
            created.append(finding)

    db.commit()
    for f in created:
        db.refresh(f)
    return created
