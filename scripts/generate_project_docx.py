"""
One-off generator: CBOM Platform overview as .docx
Run from repo root: pip install python-docx && python scripts/generate_project_docx.py
"""

from pathlib import Path

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_LINE_SPACING


def add_heading(doc: Document, text: str, level: int = 1):
    p = doc.add_heading(text, level=level)
    return p


def add_para(doc: Document, text: str, bold: bool = False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.space_after = Pt(6)
    return p


def main():
    out = Path(__file__).resolve().parent.parent / "docs" / "CBOM_Platform_Overview.docx"
    out.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    add_heading(doc, "CBOM Crypto Risk Engine", 0)
    add_para(
        doc,
        "Project overview, problem statement, architecture, and technology stack. "
        "Editable document generated for documentation and reporting.",
    )

    add_heading(doc, "1. Problem statement", 1)
    add_para(
        doc,
        "Software relies heavily on cryptography (TLS, keys, algorithms, libraries), but "
        "crypto risk is hard to see and govern from CBOM (Cryptography Bill of Materials) data alone. "
        "Teams need ingestion, normalization, storage (e.g. PostgreSQL), and a deterministic rule engine "
        "so policies produce findings, severity, scores, and priority bands (P0–P4)—not ad-hoc review.",
    )
    add_para(
        doc,
        "LLM / Groq-based Cyber AI can assist with explanations and chat but must not decide risk; "
        "deterministic rules remain the source of truth for scoring and auditability. This project "
        "ingests CBOM uploads and turns them into actionable crypto risk with evidence and remediation, "
        "while keeping optional AI separate from risk evaluation.",
    )

    add_heading(doc, "2. Solution", 1)
    add_para(
        doc,
        "Our CBOM Crypto Risk Engine turns a Cryptography Bill of Materials (JSON or YAML) into "
        "structured inventory and policy-based risk findings. Users upload or paste a CBOM via a React "
        "dashboard; the FastAPI backend parses it, normalizes values (e.g. TLS, algorithms, library "
        "versions), and stores services, endpoints, protocols, libraries, algorithms, and keys/certs in "
        "PostgreSQL, keeping the raw CBOM for audit.",
    )
    add_para(
        doc,
        "A YAML policy drives a deterministic rule engine (TLS strength, RSA size, certificate expiry, "
        "vulnerable libraries via a mock CVE client, HSM vs software key storage). Each hit becomes a "
        "finding with evidence, remediation, severity, a numeric score, and a priority band (P0–P4). "
        "Scoring weights severity with exposure, data sensitivity, and service criticality.",
    )
    add_para(
        doc,
        "REST APIs expose findings, per-service risk and summaries, plain-language CBOM text, and "
        "optional remediation tickets. Cyber AI (Groq) answers security-style questions in chat but "
        "does not affect scores or findings—rules stay the source of truth for crypto risk.",
    )

    add_heading(doc, "3. High-level architecture", 1)
    add_para(
        doc,
        "The system has three parts: (1) a Python backend that accepts CBOM (JSON/YAML), stores data, "
        "runs deterministic crypto rules, and exposes a REST JSON API; (2) PostgreSQL for services, "
        "parsed inventory, and findings; (3) a React + Vite dashboard in the browser that calls the API "
        "(upload, risk, findings, optional Cyber AI). Flow: browser → React → FastAPI → PostgreSQL; "
        "optional Groq only for chat, not for scoring.",
    )

    add_heading(doc, "4. End-to-end pipeline", 1)
    steps = [
        "Ingestion — POST /cbom/upload (and async job endpoints).",
        "Normalization — normalization/ canonicalizes the document.",
        "Storage — SQLAlchemy persists services, endpoints, protocols, libraries, algorithms, keys_certs, findings; JSONB for raw CBOM and evidence.",
        "Enrichment — policy/CVE-style intelligence (mockable, swappable).",
        "Rule engine — risk_engine/ applies fixed rules (TLS, RSA size, cert expiry, libraries, HSM vs software keys).",
        "Scoring — scoring/ produces numeric score and P0–P4 bands.",
        "Output — /findings, /services/{id}/risk, tickets, summaries.",
        "Optional LLM — llm/ for explanation text only, not authoritative risk.",
        "Cyber AI — /cyber-ai/chat, /cyber-ai/status; does not change CBOM risk scores.",
    ]
    for s in steps:
        doc.add_paragraph(s, style="List Bullet")

    add_heading(doc, "5. Backend technology stack", 1)
    add_para(
        doc,
        "Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2, psycopg, Pydantic / pydantic-settings, PyYAML, "
        "Alembic, pytest, httpx. Application entry: app/main.py (CORS, routes, DB bootstrap). "
        "Policies: YAML under policies/.",
    )

    add_heading(doc, "6. Database", 1)
    add_para(
        doc,
        "PostgreSQL 16. Relational model with JSONB for flexibility and audit trails on raw CBOM and finding evidence.",
    )

    add_heading(doc, "7. Frontend (dashboard)", 1)
    add_para(
        doc,
        "React 18, Vite, CSS, Fetch to VITE_API_BASE (e.g. http://localhost:18000 in Docker). "
        "Features: CBOM file and paste upload, service risk, summary, plain text export, findings, "
        "Cyber AI with optional attachments.",
    )

    add_heading(doc, "8. Docker Compose", 1)
    add_para(
        doc,
        "Services: db (Postgres), app (FastAPI on host port 18000), dashboard (Vite dev on host 15173). "
        "Environment: DATABASE_URL, GROQ_API_KEY, GROQ_MODEL, GROQ_VISION_MODEL.",
    )

    add_heading(doc, "9. Design principles", 1)
    principles = [
        "Deterministic rules are the source of truth for risk.",
        "AI (LLM / Cyber AI) is isolated from scoring decisions.",
        "Auditability via evidence storage and structured findings.",
        "Alembic for versioned schema migrations.",
    ]
    for p in principles:
        doc.add_paragraph(p, style="List Bullet")

    add_heading(doc, "10. Key API endpoints (summary)", 1)
    endpoints = [
        "GET /health — health check",
        "GET /cyber-ai/status — Groq configured or not",
        "POST /cyber-ai/chat — messages and optional attachments",
        "POST /cbom/upload — synchronous CBOM upload",
        "POST /cbom/upload/async — async ingestion",
        "GET /cbom/jobs/{job_id} — job status",
        "GET /findings — list findings",
        "GET /services/{id}/risk — risk summary",
        "POST /services/{id}/tickets — remediation tickets (where implemented)",
    ]
    for e in endpoints:
        doc.add_paragraph(e, style="List Bullet")

    doc.save(out)
    print(f"Wrote: {out}")


if __name__ == "__main__":
    main()
