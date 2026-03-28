from dataclasses import dataclass


@dataclass
class VulnerabilityIntel:
    vulnerable: bool
    severity: str | None
    cve: str | None


class MockCVEClient:
    def lookup(self, library_name: str, version: str, policy: dict) -> VulnerabilityIntel:
        db = policy.get("vulnerable_libraries", {})
        entry = db.get(library_name.lower(), {})
        details = entry.get(version)
        if not details:
            return VulnerabilityIntel(vulnerable=False, severity=None, cve=None)
        return VulnerabilityIntel(vulnerable=True, severity=details.get("severity", "HIGH"), cve=details.get("cve"))
