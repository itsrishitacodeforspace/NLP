# Contributing to BharatContract AI

Thank you for your interest in contributing to BharatContract AI!

## Development Setup

1. **Prerequisites:**
   - Python 3.10 to 3.12
   - `uv` package manager (`https://docs.astral.sh/uv/`)

2. **Clone & Install:**
   ```bash
   git clone https://github.com/itsrishitacodeforspace/NLP.git
   cd NLP
   uv sync --extra dev
   ```

3. **Running Quality Checks:**
   ```bash
   # Linting
   uv run ruff check .

   # Format check
   uv run ruff format --check .

   # Test suite
   uv run pytest -q

   # Dataset & model provenance
   uv run python scripts/verify_provenance.py
   ```

## Development Guidelines

- **Architecture:** Pipeline order must strictly follow `parse -> segment -> classify -> NER -> obligations -> risk rules -> score`.
- **Graceful Degradation:** All external dependencies (Neo4j, Postgres, Celery, Heavy ML) must degrade gracefully when unavailable.
- **Explainability:** All risk rules must provide clear explanations, affected parties, and statutory rationale.
