# Architecture — AI Act Compliance Analyzer

## Overview

Monorepo with a FastAPI backend and React frontend. The assessment pipeline (LangGraph + RAG + knowledge graph) is stubbed in Step 1 and will be wired in subsequent weeks.

## Knowledge base layers

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 3 — Vector index (current)                           │
│  Chroma + sentence-transformers on curated articles only    │
│  backend/data/vectorstore/ai_act                            │
└───────────────────────────────┬─────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────┐
│  Layer 2 — Curated decision KB + obligations graph (current) │
│  kb/ai_act_articles/ + obligations_graph.json + graph_loader   │
└───────────────────────────────┬─────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────┐
│  Layer 1 — Raw PDF/TXT source (current)                     │
│  backend/app/kb/raw/                                        │
│  eu_ai_act_2024_1689.pdf  (optional official PDF)           │
│  eu_ai_act_2024_1689.txt  (converted full regulation text)  │
│  source_metadata.json       (traceability metadata)         │
└─────────────────────────────────────────────────────────────┘
```

**Layer 1 — Raw source:** the full official regulation text (PDF converted to TXT) plus `source_metadata.json`. Loaded and validated by `app.kb.raw_source_loader`. Kept for traceability; **not** vector-indexed.

**Layer 2 — Curated decision KB + obligations graph:** decision-critical sections in `kb/ai_act_articles/` (from `prepare_curated_kb`) plus the deterministic obligations graph (`obligations_graph.json`) loaded by `graph_loader.py`.

**Layer 3 — Retrieval indexes:** Chroma dense index plus in-memory BM25 over the same curated chunks. Hybrid retrieval fuses both via Reciprocal Rank Fusion. **Raw TXT/PDF is not indexed in the MVP.**

## Curated KB → retriever flow

```
ai_act_articles/*.md
        │
        ▼
document_loader.py   parse frontmatter + section chunking
        │
        ├──────────────────────────────┐
        ▼                              ▼
ingest_ai_act.py                 bm25_retriever.py
Chroma rebuild                   in-memory BM25 index
(all-MiniLM-L6-v2)               (rank-bm25)
        │                              │
        ▼                              │
retriever.py                         │
retrieve_ai_act_context()            │
(dense)                              │
        │                              │
        └──────────┬───────────────────┘
                   ▼
         hybrid_retriever.py
         retrieve_ai_act_context_hybrid()
         (RRF fusion, rrf_k=60)
                   │
                   ▼
    list[dict] with content + article metadata + score
```

- **Indexed:** 13 curated decision-critical Markdown files only.
- **Not indexed:** `backend/app/kb/raw/eu_ai_act_2024_1689.txt` and PDF.
- **Retrieval alternatives:** curated chunks → dense retriever; curated chunks → BM25 retriever; dense + BM25 → hybrid retriever.
- **No LangChain** in the retrieval layer — direct Chroma + sentence-transformers + rank-bm25.

Prepare raw source, curated KB, vector index, and validate graph:

```powershell
cd backend
python -m app.kb.raw_source_loader
python -m app.kb.prepare_curated_kb
python -m app.kb.ingest_ai_act
pytest tests/test_graph_mapping.py
pytest tests/test_retriever.py
```

## Deterministic obligations graph

```
Risk classification (RAG, future)
        │
        ▼  risk_tier: prohibited | high-risk | limited-risk | minimal-risk | gpai
        │
Obligation mapping (graph lookup, deterministic)
        │
        ▼  list[Obligation] from obligations_graph.json
```

- **RAG classifies** — semantic retrieval over curated KB articles proposes a risk tier with citations.
- **Graph maps obligations** — `get_obligations_for_risk()` performs a deterministic JSON lookup; no LLM call.

The graph is consultant-editable JSON. High-risk maps to Articles 9–15; limited-risk to Article 50; prohibited to Article 5 escalation; minimal-risk has no mandatory obligations; GPAI has Chapter V placeholders.

Prepare raw source, curated KB, vector index, and validate graph:

```powershell
cd backend
python -m app.kb.raw_source_loader
python -m app.kb.prepare_curated_kb
python -m app.kb.ingest_ai_act
pytest tests/test_graph_mapping.py
pytest tests/test_retriever.py
```

## Repository layout

```
backend/
  app/
    main.py                 FastAPI entry point, CORS, router mounting
    api/                    REST route handlers
    core/                   Config, constants, structured logging
    schemas/                Pydantic contracts (input, profile, risk, obligations, gaps, report)
    kb/                     Knowledge base: raw source, articles, retriever, graph
      raw/                  Official PDF/TXT + source_metadata.json
      raw_source_loader.py  Load and validate local TXT source
      prepare_curated_kb.py Extract/scaffold decision-critical Markdown articles
      document_loader.py    Parse curated Markdown and build metadata-preserving chunks
      ingest_ai_act.py      Build/rebuild Chroma vector index over curated KB
      retriever.py          Dense retrieval + method dispatcher
      bm25_retriever.py     Lexical BM25 retrieval over curated chunks
      hybrid_retriever.py   Dense + BM25 RRF fusion retrieval
      graph_loader.py       Deterministic obligations graph loader
      obligations_graph.json Consultant-editable obligation mappings by risk tier
      ai_act_articles/      Curated Art. 5, 6, Annex III, 50, Chap. V, 9–15, 113
    pipeline/               LangGraph nodes and state (stubbed)
    llm/                    Claude client, prompts, JSON parser (stubbed)
    reports/                PDF generator (stubbed)
    evaluation/             Gold set and metrics harness (stubbed)
  tests/                    pytest suite
  data/                     Raw, processed, and vector store data directories

frontend/
  src/
    api/                    HTTP client and assessment API functions
    types/                  TypeScript interfaces mirroring backend schemas
    components/layout/      App shell (header, nav, footer)
    pages/                  Home, New Assessment, Assessment Result
```

## Request flow (Step 1)

```
Browser (React)
  → POST /api/assessments  { system_name, description }
  ← AssessmentResponse (mock, is_mock: true)

Browser (React)
  → GET /api/reports/{id}
  ← ReportPlaceholderResponse (not_generated)
```

## Future pipeline (planned)

```
Input → Profiling (LLM)
      → Risk Classification (RAG + citations)
      → Obligations Mapping (deterministic graph)
      → Gap Analysis (doc comparison)
      → Human Validation Gate (LangGraph interrupt)
      → PDF Report (ReportLab)
```

Conditional branches:
- **A**: Art. 5 prohibited practice → immediate human escalation
- **B**: Low confidence / borderline → mandatory human review
- **C**: Insufficient evidence → `information_missing`, no invention

## API contract

### GET /api/health

```json
{ "status": "ok", "service": "ai-act-compliance-analyzer" }
```

### POST /api/assessments

Request:
```json
{ "system_name": "...", "description": "..." }
```

Response: `AssessmentResponse` with `is_mock: true`, `risk.tier: "unknown"`, empty obligations/gaps.

### GET /api/reports/{assessment_id}

Response: placeholder status until PDF generation is implemented.

## Development setup

- Backend: from `backend/` → `uvicorn app.main:app --reload --port 8000`
- Frontend: from `frontend/` → `npm run dev` (port 5173)
- CORS: backend allows `http://localhost:5173` via `CORS_ORIGINS` env var
- Frontend API base URL: `VITE_API_BASE_URL=http://localhost:8000`

## Technology choices

| Layer | Choice | Status |
|-------|--------|--------|
| Backend | FastAPI + Pydantic | Step 1 |
| Frontend | React + Vite + TypeScript | Step 1 |
| Orchestration | LangGraph | Planned (S3) |
| RAG | Chroma/FAISS | Planned (S1–S3) |
| Graph | JSON obligations graph | Planned (S1) |
| LLM | Claude API | Planned (S2+) |
| Reports | ReportLab | Planned (S4) |
| Auth / DB | None | Out of MVP scope |
