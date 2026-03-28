import re
from datetime import datetime

TLS_MAP = {
    "TLS1.0": "TLS 1.0",
    "TLS1.1": "TLS 1.1",
    "TLS1.2": "TLS 1.2",
    "TLS1.3": "TLS 1.3",
    "TLSv1": "TLS 1.0",
    "TLSv1.1": "TLS 1.1",
    "TLSv1.2": "TLS 1.2",
    "TLSv1.3": "TLS 1.3",
}

CIPHER_MAP = {
    "TLS_RSA_WITH_AES_128_CBC_SHA": "TLS_RSA_WITH_AES_128_CBC_SHA",
    "ECDHE-RSA-AES256-GCM-SHA384": "TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384",
}

ALGO_MAP = {
    "sha256": "SHA-256",
    "sha384": "SHA-384",
    "rsa": "RSA",
    "ecdsa": "ECDSA",
}


def normalize_tls_version(value: str) -> str:
    return TLS_MAP.get(value.strip(), value.strip().replace("v", " "))


def normalize_openssl_version(value: str) -> str:
    cleaned = value.strip()
    match = re.match(r"(?i)openssl\s*(.*)", cleaned)
    if match:
        cleaned = match.group(1).strip()
    return f"OpenSSL {cleaned}"


def normalize_cipher_suite(value: str) -> str:
    return CIPHER_MAP.get(value.strip(), value.strip().upper())


def normalize_algorithm(value: str) -> str:
    lowered = value.strip().lower()
    return ALGO_MAP.get(lowered, value.strip().upper())


def parse_dt(value: str | None):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
