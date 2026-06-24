# Prompt 01 — Full-Stack Foundation Setup

## Goal

Create a clean full-stack project foundation for the AI Act Compliance Analyzer MVP.

## Acceptance criteria

- [x] FastAPI backend with CORS, health endpoint, mock assessment endpoint, placeholder report endpoint
- [x] Pydantic schemas for all pipeline stages
- [x] Stub modules for KB, pipeline, LLM, reports, evaluation (TODO comments only)
- [x] React + Vite + TypeScript frontend with 3 pages
- [x] API client with configurable base URL
- [x] Loading and error states on assessment form
- [x] pytest tests for health endpoint and schemas
- [x] Documentation: architecture, roadmap, methodology, evaluation
- [x] `.cursorrules` with project constraints

## Explicit exclusions

- No LLM calls
- No RAG or vector store
- No populated obligations graph
- No authentication or database
- No Streamlit
- No fake legal conclusions

## Mock contract

All assessment responses include `is_mock: true` and `risk.tier: "unknown"`.
