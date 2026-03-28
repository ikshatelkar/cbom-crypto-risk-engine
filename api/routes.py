from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal, get_db
from enrichment.policy_loader import load_policy
from risk_engine.engine import evaluate_service_risk
from schemas.async_job import AsyncJobStatus, AsyncUploadResponse
from schemas.cbom import CBOMUploadRequest, CBOMUploadResponse
from schemas.cyber_ai import CyberAIChatRequest, CyberAIChatResponse, CyberAIStatusResponse
from schemas.finding import FindingOut
from services.async_ingestion import build_ingestion_task, queue
from services.finding_service import (
    get_service_cbom_plain_text,
    get_finding,
    get_service_ingestion_summary,
    get_service_plain_language_summary,
    get_service_risk,
    list_findings,
)
from services.groq_cyber_ai import build_groq_messages, groq_chat_completion_messages
from services.ingestion_service import ingest_cbom
from services.ticket_service import generate_remediation_tickets

router = APIRouter()


@router.get("/cyber-ai/status", response_model=CyberAIStatusResponse)
def cyber_ai_status():
    return CyberAIStatusResponse(configured=bool((settings.groq_api_key or "").strip()))


@router.post("/cyber-ai/chat", response_model=CyberAIChatResponse)
def cyber_ai_chat(req: CyberAIChatRequest):
    if not (settings.groq_api_key or "").strip():
        raise HTTPException(
            status_code=503,
            detail="Cyber AI is not configured. Set the GROQ_API_KEY environment variable.",
        )
    try:
        messages, model = build_groq_messages(req)
        reply = groq_chat_completion_messages(messages, model)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    return CyberAIChatResponse(reply=reply)


@router.post("/cbom/upload", response_model=CBOMUploadResponse)
def upload_cbom(req: CBOMUploadRequest, db: Session = Depends(get_db)):
    service = ingest_cbom(db, req.cbom, req.format)
    db.refresh(service, attribute_names=["endpoints", "libraries", "keys_certs"])
    for ep in service.endpoints:
        db.refresh(ep, attribute_names=["protocols"])
    policy = load_policy(settings.policy_path)
    findings = evaluate_service_risk(db, service, policy)
    return CBOMUploadResponse(service_id=service.id, service_name=service.name, findings_created=len(findings))


@router.post("/cbom/upload/async", response_model=AsyncUploadResponse)
def upload_cbom_async(req: CBOMUploadRequest):
    job = queue.enqueue(
        build_ingestion_task(
            db_factory=SessionLocal,
            payload=req.cbom,
            fmt=req.format,
            policy_path=settings.policy_path,
        )
    )
    return AsyncUploadResponse(job_id=job.job_id, status=job.status)


@router.get("/cbom/jobs/{job_id}", response_model=AsyncJobStatus)
def get_cbom_job(job_id: str):
    job = queue.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return AsyncJobStatus(
        job_id=job.job_id,
        status=job.status,
        service_id=job.service_id,
        findings_created=job.findings_created,
        error=job.error,
    )


@router.get("/findings", response_model=list[FindingOut])
def get_findings(db: Session = Depends(get_db)):
    return list_findings(db)


@router.get("/findings/{finding_id}", response_model=FindingOut)
def get_finding_by_id(finding_id: str, db: Session = Depends(get_db)):
    finding = get_finding(db, finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding


@router.get("/services/{service_id}/risk")
def get_risk(service_id: int, db: Session = Depends(get_db)):
    return get_service_risk(db, service_id)


@router.get("/services/{service_id}/summary")
def get_service_summary(service_id: int, db: Session = Depends(get_db)):
    summary = get_service_ingestion_summary(db, service_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Service not found")
    return summary


@router.get("/services/{service_id}/summary/plain")
def get_service_plain_summary(service_id: int, db: Session = Depends(get_db)):
    summary = get_service_plain_language_summary(db, service_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Service not found")
    return summary


@router.get("/services/{service_id}/cbom/plain")
def get_service_cbom_plain(service_id: int, db: Session = Depends(get_db)):
    plain = get_service_cbom_plain_text(db, service_id)
    if not plain:
        raise HTTPException(status_code=404, detail="Service not found")
    return plain


@router.post("/services/{service_id}/tickets")
def generate_tickets(service_id: int, db: Session = Depends(get_db)):
    return {"service_id": service_id, "tickets": generate_remediation_tickets(db, service_id)}
