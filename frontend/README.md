# Frontend — AI Act Compliance Analyzer

React + Vite + TypeScript UI for the EY Consulting AI & Data internship MVP.

## Setup

```powershell
cd frontend
npm install
copy .env.example .env
```

On Windows PowerShell, if `npm` is blocked by execution policy, use:

```powershell
npm.cmd install
npm.cmd run dev
```

## Run

```powershell
npm.cmd run dev
```

App: http://localhost:5173

Ensure the backend is running on port 8000 (see root README).

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | *(empty)* | Backend base URL. Leave empty to use the Vite dev proxy (`/api` → `:8000`). |

## Routes

| Route | Description |
|-------|-------------|
| `/` | Home — MVP overview and pipeline description |
| `/assessments/new` | Submit a new assessment |
| `/assessments/:assessmentId` | View assessment result (8-step pipeline view) |

## Assessment persistence (temporary)

Results are stored in `localStorage` keyed by `assessment_id` until `GET /api/assessments/:id` is implemented. Navigation state is also used on first redirect after submit.

## Manual test flow

1. Open http://localhost:5173
2. Click **Start New Assessment**
3. Enter a system name and description, submit
4. Review the result page: Input → Profile → Risk → Citations → Obligations → Gaps → Validation → Report
5. Refresh the result URL — data should load from `localStorage`

## Build

```powershell
npm.cmd run build
npm.cmd run preview
```

## Components

Assessment UI lives under `src/components/assessment/`:

- `AssessmentInputForm` — input form with validation
- `RiskTierCard` — classification summary
- `CitationsTable` — legal citations table
- `ObligationsList` — mapped obligations
- `GapFindingsList` — documentation gaps
- `HumanValidationPanel` — validation placeholders
- `ReportActions` — report generation placeholders
