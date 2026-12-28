# Contributing to BharatContract AI

Thanks for your interest in contributing. This guide covers local setup, checks, and the repository conventions to keep in mind before opening a pull request.

## Development Setup

### Prerequisites

- Python **3.10–3.12**
- [`uv`](https://docs.astral.sh/uv/) package manager
- **Node.js >= 18.17** and `npm` (for the Next.js 14 frontend)

PostgreSQL, Neo4j, Redis, PyTorch/Transformers, and Tesseract OCR are optional.

### Install

```bash
git clone https://github.com/itsrishitacodeforspace/NLP.git
cd NLP

# Backend + dev tools
uv sync --extra dev

# Frontend (Next.js 14 "Redline")
npm --prefix frontend install
```

## Running Quality Checks

### Backend

```bash
uv run ruff check nlp app tests
uv run ruff format --check nlp app tests
uv run python scripts/verify_provenance.py
uv run pytest -q
```

### Frontend

```bash
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```

## Repository Conventions

- **Pipeline order:** Changes to the analysis orchestrator (`app/services/analyzer.py`) should preserve `parse -> segment -> context -> classify -> NER -> obligations -> risk rules -> score -> ContractNLI`.
- **Single taxonomy source:** Keep `nlp/taxonomy.py` (`INTERNAL_LABELS` and benchmark maps) in sync with clause classifier rules and dataset loaders.
- **Graceful degradation:** Every external dependency (PostgreSQL, Neo4j, Redis, heavy ML extras, OCR) must degrade cleanly or fall back rather than crashing the API.
- **Explainable findings & honest caveats:** Risk rules should provide clear rationales, affected parties, and statutory context. Keep unverified citations marked `verified_on: null` and keep data-lineage claims separate from accuracy claims.
- **Edit `nlp/*`, not root duplicates:** Top-level mirrors (`clause_classification/`, `ner/`, `risk_scoring/`, etc.) exist solely for the Docker build (`COPY . .` + `PYTHONPATH=/app`). Edit files under `nlp/*`; `tests/test_no_stale_duplicates.py` checks byte consistency.
- **Configuration & timestamps:** Read settings via `app.core.config.get_settings()` (not raw `os.environ`) and use `app.core.time.utcnow()` instead of `datetime.utcnow()`.
- **Generated files:** Do not commit `.env`, `uploads/`, `logs/`, or `frontend/openapi.json`. If API schemas change, regenerate and commit `frontend/src/types/api.ts` via `npm --prefix frontend run generate:api`.
