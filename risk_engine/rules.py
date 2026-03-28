from dataclasses import dataclass
from datetime import datetime, timezone
import uuid

from enrichment.cve_client import MockCVEClient


@dataclass
class RuleOutput:
    finding_id: str
    service: str
    severity: str
    evidence: dict
    policy_reference: str
    remediation: str
    exposure: float
    time_factor: float = 1.0


def tls_version_rule(service, endpoint, protocol, policy) -> RuleOutput | None:
    policy_ref = "POL-TLS-MIN-1.2"
    if protocol.tls_version in {"TLS 1.0", "TLS 1.1"}:
        return RuleOutput(
            finding_id=str(uuid.uuid4()),
            service=service.name,
            severity="HIGH",
            evidence={"endpoint": endpoint.uri, "tls_version": protocol.tls_version},
            policy_reference=policy_ref,
            remediation="Disable legacy TLS and enforce TLS 1.2+ only.",
            exposure=1.5 if endpoint.is_public else 1.0,
        )
    return None


def rsa_key_size_rule(service, key_cert, _policy) -> RuleOutput | None:
    if key_cert.key_algorithm.upper() == "RSA" and key_cert.key_size < 2048:
        return RuleOutput(
            finding_id=str(uuid.uuid4()),
            service=service.name,
            severity="HIGH",
            evidence={"key_algorithm": key_cert.key_algorithm, "key_size": key_cert.key_size},
            policy_reference="POL-KEY-RSA-2048",
            remediation="Rotate to RSA 2048+ or migrate to ECDSA P-256+.",
            exposure=1.0,
        )
    return None


def cert_expiry_rule(service, key_cert, _policy) -> RuleOutput | None:
    if not key_cert.cert_expiry:
        return None
    now = datetime.now(timezone.utc)
    expiry = key_cert.cert_expiry
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    days_left = (expiry - now).days
    if days_left < 30:
        tf = 1.5 if days_left < 7 else 1.2
        return RuleOutput(
            finding_id=str(uuid.uuid4()),
            service=service.name,
            severity="HIGH",
            evidence={"cert_expiry": key_cert.cert_expiry.isoformat(), "days_left": days_left},
            policy_reference="POL-CERT-ROTATE-30D",
            remediation="Renew certificate and automate rotation before 30-day threshold.",
            exposure=1.0,
            time_factor=tf,
        )
    return None


def vulnerable_library_rule(service, library, policy, cve_client: MockCVEClient) -> RuleOutput | None:
    intel = cve_client.lookup(library.name, library.version, policy)
    if intel.vulnerable:
        sev = intel.severity or "HIGH"
        return RuleOutput(
            finding_id=str(uuid.uuid4()),
            service=service.name,
            severity=sev,
            evidence={"library": library.name, "version": library.version, "cve": intel.cve},
            policy_reference="POL-LIB-CVE-BLOCK",
            remediation="Upgrade to a non-vulnerable version listed in approved crypto baseline.",
            exposure=1.0,
        )
    return None


def hsm_storage_rule(service, key_cert, policy) -> RuleOutput | None:
    hsm_required = policy.get("controls", {}).get("hsm_required", False)
    if hsm_required and key_cert.storage.lower() == "software":
        return RuleOutput(
            finding_id=str(uuid.uuid4()),
            service=service.name,
            severity="HIGH",
            evidence={"storage": key_cert.storage, "key_algorithm": key_cert.key_algorithm},
            policy_reference="POL-KEY-HSM-REQ",
            remediation="Move private key material to HSM/KMS-backed storage immediately.",
            exposure=1.0,
        )
    return None
