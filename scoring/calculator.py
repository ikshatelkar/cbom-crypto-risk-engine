SEVERITY_WEIGHT = {
    "LOW": 1.0,
    "MEDIUM": 2.0,
    "HIGH": 3.0,
    "CRITICAL": 4.0,
}

SENSITIVITY = {
    "low": 0.8,
    "medium": 1.0,
    "high": 1.3,
}

CRITICALITY = {
    "low": 0.8,
    "medium": 1.0,
    "high": 1.4,
}


def priority_band(score: float) -> str:
    if score >= 18:
        return "P0"
    if score >= 13:
        return "P1"
    if score >= 9:
        return "P2"
    if score >= 5:
        return "P3"
    return "P4"


def calculate_score(*, severity: str, exposure: float, data_sensitivity: str, service_criticality: str, time_factor: float) -> tuple[float, str]:
    score = (
        SEVERITY_WEIGHT.get(severity, 1.0)
        * exposure
        * SENSITIVITY.get(data_sensitivity.lower(), 1.0)
        * CRITICALITY.get(service_criticality.lower(), 1.0)
        * time_factor
    )
    score = round(score, 2)
    return score, priority_band(score)
