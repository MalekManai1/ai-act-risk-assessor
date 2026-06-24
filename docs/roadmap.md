# Roadmap — AI Act Compliance Analyzer

6-week internship plan aligned with [cahier-des-charges.md](cahier-des-charges.md), adjusted for React-first UI.

## S1 — Foundation + knowledge base scaffold

- [x] Full-stack project foundation (FastAPI + React/Vite)
- [x] Pydantic schemas and API contracts
- [x] Placeholder endpoints with mock responses
- [ ] KB ingestion: Art. 5, 6+Annexe III, 50, Chap. V, 9–15 (EUR-Lex)
- [ ] Vector index (Chroma/FAISS)
- [ ] Obligations graph population (JSON)
- [ ] Gold set seed (~25–30 cases, labels validated by supervisor)

## S2 — Profiling + data ingestion

- [ ] Ingest Dutch Algorithm Register + Hugging Face model cards
- [ ] LLM profiling step (structured JSON output)
- [ ] Wire profiling node into pipeline
- [ ] React UI: improve assessment form (file upload prep)

## S3 — Classification + obligations (end-to-end slice)

- [ ] RAG risk classification with article citations
- [ ] Deterministic obligation mapping via graph
- [ ] Conditional branches A/B/C in LangGraph
- [ ] Demonstrable slice: input → profile → classify → obligations

## S4 — Gaps + report + human gate

- [ ] Documentation gap analysis
- [ ] Human validation gate (`interrupt()`)
- [ ] PDF report generation (ReportLab): date, KB version, disclaimer, evidence table
- [ ] Full FastAPI pipeline integration

## S5 — Polish + deployment

- [ ] React UI: result review, human validation workflow, PDF download
- [ ] Docker containerization
- [ ] Internal demo
- [ ] (SHOULD) Hugging Face MCP Server for dynamic model cards

## S6 — Evaluation + handover (bonus)

- [ ] Full gold-set evaluation (precision/recall per class, citation faithfulness)
- [ ] Methodology guide
- [ ] Soutenance + passation

## Explicitly deferred (post-MVP)

- Authentication
- Neo4j / production graph database
- MCP server exposing RAG as tool
- Cloud deployment
- Streamlit UI (replaced by React from S1)

## Key milestone

End of S3: system traverses profiling → classification → obligations → gaps → report path (API/CLI, UI optional).
