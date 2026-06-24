# AI Act Compliance Analyzer

EU AI Act readiness pre-assessment prototype for **EY Consulting AI & Data** (Responsible AI).

Internship MVP by Malek Manai — ESPRIT, Cycle ingénieur IA.

## Step 1–3 — Foundation + contracts + UI skeleton

This repository provides a **full-stack scaffold** with shared Pydantic/TypeScript contracts, placeholder API endpoints, mock assessment responses, and a demo-ready React UI. No LLM, RAG, knowledge graph population, or legal classification is implemented yet.

All assessment outputs are clearly marked as **MOCK** — not legal conclusions.

## Architecture

```
frontend/          React + Vite + TypeScript UI
backend/           FastAPI + Pydantic API
docs/              Specifications, roadmap, methodology
```

See [docs/architecture.md](docs/architecture.md) for details.

## Quick start

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm.cmd run dev
```

App: http://localhost:5173

**Windows note:** use `npm.cmd` if PowerShell blocks `npm.ps1`.

### Manual demo flow

1. Start backend and frontend (two terminals)
2. Open http://localhost:5173
3. **New Assessment** → submit a description
4. Review the 8-step pipeline result at `/assessments/:id`

### Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -v
```

## API endpoints (Step 1)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/assessments` | Create mock assessment |
| GET | `/api/reports/{assessment_id}` | Placeholder report status |

## Documentation

- [Cahier des charges](docs/cahier-des-charges.md) — project specification
- [Roadmap](docs/roadmap.md) — 6-week plan
- [Architecture](docs/architecture.md) — technical design
- [Methodology](docs/methodology.md) — assumptions and constraints
- [Evaluation](docs/evaluation.md) — gold-set metrics (future)

## UI note

The cahier des charges lists Streamlit as the MVP UI fallback. This project uses **React + Vite** from Step 1 per the internship implementation plan.
