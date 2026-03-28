import json
from datetime import datetime, timedelta, timezone

from risk_engine.rules import cert_expiry_rule, hsm_storage_rule, rsa_key_size_rule, tls_version_rule


class Obj:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


def test_tls_rule_high_for_legacy_versions():
    service = Obj(name="svc")
    endpoint = Obj(uri="https://x", is_public=True)
    protocol = Obj(tls_version="TLS 1.0")
    out = tls_version_rule(service, endpoint, protocol, {})
    assert out is not None
    assert out.severity == "HIGH"


def test_rsa_key_rule_high_under_2048():
    service = Obj(name="svc")
    key = Obj(key_algorithm="RSA", key_size=1024)
    out = rsa_key_size_rule(service, key, {})
    assert out is not None
    assert out.policy_reference == "POL-KEY-RSA-2048"


def test_cert_expiry_rule_high_under_30_days():
    service = Obj(name="svc")
    key = Obj(cert_expiry=datetime.now(timezone.utc) + timedelta(days=10))
    out = cert_expiry_rule(service, key, {})
    assert out is not None
    assert out.severity == "HIGH"


def test_hsm_required_software_key_storage_flags_high():
    service = Obj(name="svc")
    key = Obj(storage="software", key_algorithm="RSA")
    out = hsm_storage_rule(service, key, {"controls": {"hsm_required": True}})
    assert out is not None
    assert out.policy_reference == "POL-KEY-HSM-REQ"


def test_fixture_loadable():
    with open("tests/fixtures/sample_cbom.json", "r", encoding="utf-8") as f:
        fixture = json.load(f)
    assert fixture["service"]["name"] == "payments-api"
