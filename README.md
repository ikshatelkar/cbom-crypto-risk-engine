# CBOM Crypto Risk Engine

Production-oriented deterministic crypto risk engine for CBOM ingestion, normalization, enrichment, scoring, and actionable findings.

## Architecture

Pipeline:
1. Ingestion (`POST /cbom/upload`)
   - Async ingestion path (`POST /cbom/upload/async`, `GET /cbom/jobs/{job_id}`)
2. Normalization (`normalization/canonicalizer.py`)
3. Storage (PostgreSQL, raw + structured tables)
4. Enrichment (mock CVE + YAML policy intelligence)
5. Deterministic Rule Engine (`risk_engine/rules.py`)
6. Scoring (`scoring/calculator.py`)
7. Optional LLM explanation layer (`llm/`)
8. Output (`/findings`, `/services/{id}/risk`, remediation ticket generation)
9. **Cyber AI** (optional): Groq-powered chat for cybersecurity / technical Q&A (`/cyber-ai/chat`). Does not affect CBOM risk scores.

Deterministic rules are source-of-truth. LLM is isolated for explanation/remediation text only. Cyber AI is a separate assistant and is not used to decide risk.

## Project Layout

```
cbom-platform/
  app/ api/ models/ schemas/ services/
  normalization/ enrichment/ risk_engine/ scoring/ llm/
  policies/ tests/ scripts/
  docker-compose.yml README.md
```

## Data Model

Tables implemented with FK relationships:
- `services`
- `endpoints`
- `protocols`
- `libraries`
- `algorithms`
- `keys_certs`
- `findings`

`services.raw_cbom` and `findings.evidence` are JSONB for auditability and evidence traceability.

## Implemented Rules

- TLS version below 1.2 -> HIGH
- RSA key size below 2048 -> HIGH
- Certificate expiry under 30 days -> HIGH
- Vulnerable library version via policy CVE map -> HIGH/CRITICAL
- Software key storage while HSM required -> HIGH

Each finding stores: evidence, policy reference, severity, remediation, numeric score, and priority band (P0-P4).

## Risk Scoring

`score = severity_weight * exposure * data_sensitivity * service_criticality * time_factor`

Returned as numeric score + priority band.

## Run Locally

### Option A: Docker (app + db + dashboard)
```bash
docker compose up
```

Optional **Cyber AI** (Groq): create a `.env` next to `docker-compose.yml` (or export in your shell) with:

```
GROQ_API_KEY=your_groq_api_key
```

Get a key at [Groq Console](https://console.groq.com). Override model with `GROQ_MODEL` if needed (default: `llama-3.3-70b-versatile`).

### Option B: Local Python
```bash
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Dashboard (React)
```bash
cd dashboard
npm install
npm run dev
```

## Seed Data

```bash
python scripts/seed_sample.py
```

Sample CBOM fixture is in `tests/fixtures/sample_cbom.json`.

## API Endpoints

- `GET /cyber-ai/status` — `{ "configured": true|false }` (Groq API key present)
- `POST /cyber-ai/chat` — body `{ "messages": [...], "attachments": optional [ { "filename", "mime_type", "data_base64" } ] }` → `{ "reply": "..." }` (images use `GROQ_VISION_MODEL`; text-only attachments are inlined)
- `POST /cbom/upload`
- `POST /cbom/upload/async`
- `GET /cbom/jobs/{job_id}`
- `GET /findings`
- `GET /findings/{id}`
- `GET /services/{id}/risk`
- `POST /services/{id}/tickets`

### Example Upload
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

## Versioned Migrations (Alembic)

```bash
alembic upgrade head
```

Create a new migration:
```bash
alembic revision -m "add new column"
```

## Dev Migration Bootstrap

```bash
python scripts/migrate.py
```

## Extensibility

- Rules are isolated to support migration to OPA/Rego
- Enrichment interfaces support replacing mock CVE feed with real sources
- LLM adapter is explicit and non-authoritative by design
