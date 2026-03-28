import json

from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from enrichment.policy_loader import load_policy
from risk_engine.engine import evaluate_service_risk
from services.ingestion_service import ingest_cbom


def main():
    with open("tests/fixtures/sample_cbom.json", "r", encoding="utf-8") as f:
        payload = json.load(f)

    db: Session = SessionLocal()
    try:
        svc = ingest_cbom(db, payload, "json")
        db.refresh(svc, attribute_names=["endpoints", "libraries", "keys_certs"])
        for ep in svc.endpoints:
            db.refresh(ep, attribute_names=["protocols"])
        findings = evaluate_service_risk(db, svc, load_policy(settings.policy_path))
        print(f"Seeded service {svc.name} with {len(findings)} findings")
    finally:
        db.close()


if __name__ == "__main__":
    main()
