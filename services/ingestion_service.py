from typing import Any
import re

import yaml
from sqlalchemy.orm import Session

from models.entities import Algorithm, Endpoint, KeyCert, Library, Protocol, Service
from normalization.canonicalizer import (
    normalize_algorithm,
    normalize_cipher_suite,
    normalize_openssl_version,
    normalize_tls_version,
    parse_dt,
)


def _parse_cbom(payload: dict[str, Any] | str, fmt: str) -> dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    if fmt == "yaml":
        return yaml.safe_load(payload)
    return yaml.safe_load(payload)


def _split_library(value: str) -> tuple[str, str]:
    cleaned = (value or "").strip()
    match = re.match(r"^([A-Za-z0-9._-]+)\s+([0-9][A-Za-z0-9._-]*)$", cleaned)
    if match:
        return match.group(1), match.group(2)
    return cleaned or "unknown", "unknown"


def ingest_cbom(db: Session, payload: dict[str, Any] | str, fmt: str) -> Service:
    cbom = _parse_cbom(payload, fmt)
    svc_data = cbom.get("service", {})
    metadata = cbom.get("metadata", {})
    inventory = cbom.get("cryptographic_inventory", [])

    service_name = svc_data.get("name") or metadata.get("component_name") or "unknown-service"
    owner = svc_data.get("owner") or metadata.get("owner")

    service = Service(
        name=service_name,
        environment=svc_data.get("environment", "unknown"),
        owner=owner,
        data_sensitivity=svc_data.get("data_sensitivity", "medium"),
        criticality=svc_data.get("criticality", "medium"),
        raw_cbom=cbom,
    )
    db.add(service)
    db.flush()

    for ep in cbom.get("endpoints", []):
        endpoint = Endpoint(service_id=service.id, uri=ep.get("uri", "unknown"), is_public=ep.get("is_public", False))
        db.add(endpoint)
        db.flush()
        for proto in ep.get("protocols", []):
            version = normalize_tls_version(proto.get("tls_version", ""))
            cipher = normalize_cipher_suite(proto.get("cipher_suite", ""))
            db.add(Protocol(endpoint_id=endpoint.id, tls_version=version, cipher_suite=cipher))

    for lib in cbom.get("libraries", []):
        name = lib.get("name", "unknown")
        version = lib.get("version", "unknown")
        if name.lower() == "openssl":
            version = normalize_openssl_version(version)
        db.add(Library(service_id=service.id, name=name.lower(), version=version))

    for algo in cbom.get("algorithms", []):
        db.add(
            Algorithm(
                service_id=service.id,
                name=normalize_algorithm(algo.get("name", "")),
                algorithm_type=algo.get("type", "unknown"),
                purpose=algo.get("purpose", "unknown"),
            )
        )

    for kc in cbom.get("keys_certs", []):
        db.add(
            KeyCert(
                service_id=service.id,
                key_algorithm=normalize_algorithm(kc.get("key_algorithm", "")),
                key_size=int(kc.get("key_size", 0)),
                cert_expiry=parse_dt(kc.get("cert_expiry")),
                issuer=kc.get("issuer"),
                storage=kc.get("storage", "software"),
            )
        )

    # Alternate CBOM schema support (metadata + cryptographic_inventory)
    for item in inventory:
        location = item.get("location", "unknown")
        protocol = item.get("protocol")
        cipher_suite = item.get("cipher_suite")
        algorithm = item.get("algorithm")
        key_length = item.get("key_length")
        key_storage = item.get("key_storage")
        certificate = item.get("certificate", {}) or {}
        library_value = item.get("library")

        if protocol:
            endpoint = Endpoint(service_id=service.id, uri=location, is_public=False)
            db.add(endpoint)
            db.flush()
            db.add(
                Protocol(
                    endpoint_id=endpoint.id,
                    tls_version=normalize_tls_version(str(protocol)),
                    cipher_suite=normalize_cipher_suite(str(cipher_suite or "unknown")),
                )
            )

        if library_value:
            lib_name, lib_version = _split_library(str(library_value))
            if lib_name.lower() == "openssl" and lib_version != "unknown":
                lib_version = normalize_openssl_version(lib_version)
            db.add(Library(service_id=service.id, name=lib_name.lower(), version=lib_version))

        if algorithm:
            algo_name = normalize_algorithm(str(algorithm).split("-")[0])
            db.add(
                Algorithm(
                    service_id=service.id,
                    name=algo_name,
                    algorithm_type="inventory",
                    purpose=item.get("usage", "unknown"),
                )
            )

        if key_length or certificate:
            cert_expiry = parse_dt(certificate.get("expires")) if certificate else None
            issuer = certificate.get("issuer") if certificate else None
            db.add(
                KeyCert(
                    service_id=service.id,
                    key_algorithm=normalize_algorithm(str(algorithm or "unknown").split("-")[0]),
                    key_size=int(key_length or 0),
                    cert_expiry=cert_expiry,
                    issuer=issuer,
                    storage=str(key_storage or "software"),
                )
            )

    db.commit()
    db.refresh(service)
    return service
