# Evaluation — AI Act Compliance Analyzer

## Purpose

The evaluation harness measures whether the **retriever** returns the expected AI Act articles for short, controlled system descriptions in the gold set v1.

This is an **internship-scale internal case study**, not legal certification. Labels are working assumptions and require supervisor validation for ambiguous cases.

## Gold set v1

**Location:** `backend/app/evaluation/gold_set.csv`

**Size:** 29 cases (within the 25–30 target)

| Risk tier | Cases | Expected articles |
|-----------|------:|-------------------|
| high-risk | 12 | `Article 6; Annex III` |
| limited-risk | 5 | `Article 50` |
| minimal-risk | 5 | `None` (no article target) |
| prohibited | 3 | `Article 5` |
| gpai | 3 | `Chapter V` |

**Optional column:** `assessment_focus` — `model_level`, `use_case_level`, or `mixed_model_and_use_case`. Borderline GPAI/HR cases are split rather than labelled `mixed_model_and_use_case`.

**Columns:**

- `case_id`, `system_name`, `description`
- `expected_risk_tier`, `expected_articles`, `expected_domain`
- `source_type`, `source_reference`, `notes`
- `assessment_focus` (optional): `model_level`, `use_case_level`, `mixed_model_and_use_case`

For v1, all cases use `source_type = synthetic` with empty `source_reference`.

### Why v1 uses short controlled descriptions

Gold set v1 evaluates **retrieval only** — whether `retrieve_ai_act_context()` surfaces the right curated KB articles for clear use-case wording.

We deliberately **do not** use yet:

- long uploaded documents
- public algorithm register excerpts
- Hugging Face model card summaries

Those are deferred so misses are attributable to retrieval quality, not document parsing or profiling noise.

### Ambiguous labels

Borderline cases (e.g. C026, C028) include:

`Working label — supervisor validation required.`

These are included to flag uncertainty, not to claim legally authoritative ground truth.

## Retrieval evaluation

**Command:**

```powershell
cd backend
python -m app.kb.ingest_ai_act
python -m app.evaluation.run_eval --mode retrieval --retriever dense --k 5
python -m app.evaluation.run_eval --mode retrieval --retriever bm25 --k 5
python -m app.evaluation.run_eval --mode retrieval --retriever hybrid --k 5
```

**Per case:**

1. Read `description`
2. Call `retrieve_ai_act_context(description, k)`
3. Extract `article` metadata from top-k chunks
4. Compare against `expected_articles`

**Hit definition (hit-rate@k):**

A case is a **hit@k** when **at least one** normalized expected article appears among the distinct articles retrieved in the top-k results.

Example: expected `Article 6; Annex III` → hit if top-k contains `Annex III` **or** `Article 6`.

### Minimal-risk / no expected article cases

Cases with `expected_articles = None` (minimal-risk demos) are **skipped** from hit-rate calculation.

They are reported separately as `Skipped no-article cases` because retrieval is not expected to target a specific AI Act article for these scenarios.

### Metrics reported

- total cases
- evaluated cases (non-skipped)
- skipped minimal-risk / no-article cases
- hit-rate@3
- hit-rate@5
- per-tier hit-rate@5
- explicit **misses** list
- retrieval **latency** (mean, median, total per eval run)

Detailed per-case output is saved to:

- `backend/data/processed/retrieval_eval_results.json` (dense, default)
- `backend/data/processed/retrieval_eval_results_bm25.json`
- `backend/data/processed/retrieval_eval_results_hybrid.json`

## Retriever comparison

Three retrieval methods are evaluated on the **same gold set v1** with identical hit definitions and metrics.

| Method | Module | Mechanism |
|--------|--------|-----------|
| **dense** | `retriever.py` | Semantic embeddings (`all-MiniLM-L6-v2`) over Chroma-indexed curated chunks |
| **bm25** | `bm25_retriever.py` | Lexical term matching (`rank-bm25`) over the same in-memory curated chunks |
| **hybrid** | `hybrid_retriever.py` | Fuses dense top-10 + BM25 top-10 with **Reciprocal Rank Fusion** (`rrf_k=60`), returns top-k |

**Dense retrieval** captures paraphrases and semantic similarity (e.g. “job candidates” ↔ “recruitment”). **BM25** rewards exact keyword overlap (e.g. “Article 50”, “chatbot”, “Annex III”). **Hybrid** combines both rank lists without averaging incompatible raw scores.

**Commands:**

```powershell
cd backend
python -m app.evaluation.run_eval --mode retrieval --retriever dense --k 5
python -m app.evaluation.run_eval --mode retrieval --retriever bm25 --k 5
python -m app.evaluation.run_eval --mode retrieval --retriever hybrid --k 5
```

**Comparison metrics:** hit-rate@3, hit-rate@5, per-tier hit-rate@5, explicit misses, and per-case latency aggregated as mean/median/total milliseconds.

All methods index **only** the 13 curated Markdown files — the raw full regulation TXT is never indexed.

## Implementation files

| File | Role |
|------|------|
| `backend/app/evaluation/gold_set.csv` | Annotated cases |
| `backend/app/evaluation/metrics.py` | Normalization and hit-rate helpers |
| `backend/app/evaluation/run_eval.py` | CLI harness (`--mode retrieval`, `--retriever`) |
| `backend/app/kb/bm25_retriever.py` | Lexical BM25 retrieval |
| `backend/app/kb/hybrid_retriever.py` | Dense + BM25 RRF fusion |
| `backend/tests/test_evaluation.py` | Unit and integration tests |
| `backend/tests/test_bm25_retriever.py` | BM25 retrieval tests |
| `backend/tests/test_hybrid_retriever.py` | Hybrid retrieval tests |

## Caveats

- Small gold set (~28 cases) → indicative metrics only
- Labels are interpretative and not legally authoritative
- Retrieval quality depends on curated KB wording, retriever choice (dense / BM25 / hybrid), and local embeddings (`all-MiniLM-L6-v2`)
- No citation faithfulness or classification precision/recall in v1

## Future plan

| Version | Scope |
|---------|--------|
| **v2** | Add summaries from public algorithm registers and Hugging Face model cards |
| **v3** | Add longer document excerpts and uploaded file evaluation |
| **Later** | Citation faithfulness judging, classification precision/recall per tier, gap detection |

See also [methodology.md](methodology.md) for pipeline assumptions.
