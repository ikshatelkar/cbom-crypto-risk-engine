# CBOM Crypto Risk Engine

Production-oriented **deterministic crypto risk engine** for **CBOM** (Cryptography Bill of Materials) ingestion, normalization, policy evaluation, scoring, and actionable **findings**—with an optional **Groq**-powered **Cyber AI** chat that does **not** affect risk scores.

---

## Problem

Software relies heavily on **cryptography** (TLS, keys, algorithms, libraries), but **crypto risk** is hard to see and govern from CBOM data alone. Teams need **ingestion**, **normalization**, **storage**, and a **deterministic rule engine** so **policies** produce **findings**, **severity**, **scores**, and **priority bands (P0–P4)**. **LLM / Cyber AI** can assist with chat but must **not** decide risk; **rules** remain the **source of truth**.

## Solution

The engine turns a CBOM (**JSON** or **YAML**) into **structured inventory** and **policy-based findings**. Users upload or paste a CBOM via the **React** dashboard; **FastAPI** parses and **normalizes** values (TLS, algorithms, library versions), then stores **services**, **endpoints**, **protocols**, **libraries**, **algorithms**, and **keys/certs** in **PostgreSQL**, keeping **raw CBOM** for audit.

A **YAML policy** drives the **rule engine** (TLS strength, RSA size, certificate expiry, vulnerable libraries via a **mock CVE** client, HSM vs software key storage). Each violation becomes a **finding** with **evidence**, **remediation**, **severity**, a **numeric score**, and **P0–P4** band. **Scoring** weights **severity** with **exposure**, **data sensitivity**, and **service criticality**.

**REST APIs** expose findings, per-service **risk** and **summaries**, plain-language CBOM text, and optional **remediation tickets**. **Cyber AI** answers security-style questions but **does not** change scores or findings.

---

## Tech stack

| Layer | Technologies |
|--------|----------------|
| API | **Python 3.11**, **FastAPI**, **Uvicorn** |
| Data | **PostgreSQL 16**, **SQLAlchemy 2**, **psycopg**, **Alembic** |
| Config / validation | **Pydantic**, **pydantic-settings**, **PyYAML** |
| Frontend | **React 18**, **Vite** |
| Optional AI | **Groq** API (`GROQ_API_KEY`) |
| Tests | **pytest** |

---

## Architecture

Pipeline:

1. **Ingestion** — `POST /cbom/upload`  
   - Async: `POST /cbom/upload/async`, `GET /cbom/jobs/{job_id}`
2. **Normalization** — `normalization/canonicalizer.py`
3. **Storage** — PostgreSQL, raw + structured tables
4. **Enrichment** — mock CVE + YAML policy intelligence
5. **Deterministic rule engine** — `risk_engine/rules.py`
6. **Scoring** — `scoring/calculator.py`
7. **Optional LLM explanation layer** — `llm/`
8. **Output** — `/findings`, `/services/{id}/risk`, remediation ticket generation
9. **Cyber AI** (optional) — Groq chat — `POST /cyber-ai/chat`. **Does not affect CBOM risk scores.**

Deterministic rules are **source-of-truth**. LLM is isolated for explanation/remediation text only. Cyber AI is separate and is **not** used to decide risk.

## Project layout

```
cbom-platform/
  app/ api/ models/ schemas/ services/
  normalization/ enrichment/ risk_engine/ scoring/ llm/
  policies/ tests/ scripts/ docs/
  docker-compose.yml README.md
```

## Data model

Tables (FK-linked):

- `services`
- `endpoints`
- `protocols`
- `libraries`
- `algorithms`
- `keys_certs`
- `findings`

`services.raw_cbom` and `findings.evidence` use **JSONB** for auditability and evidence traceability.

## Implemented rules

- TLS version below 1.2 → HIGH
- RSA key size below 2048 → HIGH
- Certificate expiry under 30 days → HIGH
- Vulnerable library version via policy CVE map → HIGH/CRITICAL
- Software key storage while HSM required → HIGH

Each finding stores: **evidence**, **policy reference**, **severity**, **remediation**, **numeric score**, and **priority band (P0–P4)**.

## Risk scoring

`score = severity_weight × exposure × data_sensitivity × service_criticality × time_factor`

Returned as numeric score + priority band.

---

## Quick start

### Docker (API + database + dashboard)

```bash
docker compose up
```

| Service | Host port | Notes |
|---------|-----------|--------|
| API | **18000** | FastAPI |
| PostgreSQL | **55432** | DB `cbom` |
| Dashboard | **15173** | Vite dev → set `VITE_API_BASE` if needed |

Optional **Cyber AI**: create `.env` next to `docker-compose.yml`:

```env
GROQ_API_KEY=your_groq_api_key
```

Get a key at [Groq Console](https://console.groq.com). Override with `GROQ_MODEL` (default: `llama-3.3-70b-versatile`) and `GROQ_VISION_MODEL` for image attachments.

Copy `.env.example` to `.env` and adjust as needed. **Never commit `.env`.**

### Local Python (API only)

```bash
python -m venv .venv
. .venv/Scripts/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Set `DATABASE_URL` to your PostgreSQL instance (see `.env.example`).

### Dashboard (React)

```bash
cd dashboard
npm install
npm run dev
```

Point `VITE_API_BASE` at your API (e.g. `http://localhost:8000` or `http://localhost:18000`).

---

## Seed data

```bash
python scripts/seed_sample.py
```

Sample CBOM: `tests/fixtures/sample_cbom.json`.

## API endpoints

- `GET /health` — health check
- `GET /cyber-ai/status` — `{ "configured": true|false }`
- `POST /cyber-ai/chat` — `{ "messages": [...], "attachments": optional }` → `{ "reply": "..." }`
- `POST /cbom/upload`
- `POST /cbom/upload/async`
- `GET /cbom/jobs/{job_id}`
- `GET /findings`
- `GET /findings/{id}`
- `GET /services/{id}/risk`
- `GET /services/{id}/summary`
- `GET /services/{id}/summary/plain`
- `GET /services/{id}/cbom/plain`
- `POST /services/{id}/tickets`

### Example upload body

```json
{
  "format": "json",
  "cbom": {
    "service": {"name": "payments-api"},
    "endpoints": [],
    "libraries": [],
    "algorithms": [],
    "keys_certs": []
  }
}
```

## Testing

```bash
pytest -q
```

## Database migrations (Alembic)

```bash
alembic upgrade head
```

Create a new migration:

```bash
alembic revision -m "add new column"
```

Dev bootstrap:

```bash
python scripts/migrate.py
```

## Documentation export

Regenerate the Word overview (requires `python-docx`):

```bash
pip install python-docx
python scripts/generate_project_docx.py
```

Output: `docs/CBOM_Platform_Overview.docx`.

## Extensibility

- Rules are isolated to support migration to **OPA/Rego**
- Enrichment interfaces support replacing mock CVE feed with real sources
- LLM adapter is explicit and **non-authoritative** by design
