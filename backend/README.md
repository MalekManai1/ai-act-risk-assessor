# Backend — AI Act Compliance Analyzer

FastAPI backend for the EY Consulting AI & Data internship MVP.

## Step 1 scope

This foundation provides placeholder API endpoints only. All assessment outputs are **mock data** — not legal conclusions.

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Run

```powershell
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## Tests

```powershell
pytest -v
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/assessments` | Create mock assessment |
| GET | `/api/reports/{assessment_id}` | Placeholder report status |

## Knowledge base — local raw source

Place the converted regulation text at `app/kb/raw/eu_ai_act_2024_1689.txt`, then:

```powershell
python -m app.kb.raw_source_loader
```

Optional: keep the official PDF at `app/kb/raw/eu_ai_act_2024_1689.pdf`.

Legacy PDF text extraction (optional):

```powershell
python -m app.kb.download_regulation --from-pdf path/to/regulation.pdf
```

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ENV` | `development` | Runtime environment |
| `LOG_LEVEL` | `INFO` | Logging level |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed origins |
