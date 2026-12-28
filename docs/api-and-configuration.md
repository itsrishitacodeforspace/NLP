# API, Configuration, Security & CLI Reference

Detailed operational reference for the FastAPI backend (`app/`), Next.js 14 frontend (`frontend/`), Docker Compose stack (`docker/`), and helper scripts (`scripts/`).

---

## REST API Reference (`/api/v1`)

Interactive OpenAPI docs are served at `http://127.0.0.1:8000/docs` when the backend is running.

| Method & Path | Auth Role | Purpose |
| :--- | :--- | :--- |
| `GET /` | Public | API name, version, docs, health, and auth token URLs |
| `GET /healthz` | Public | API status, Neo4j availability probe, `env`, `auth_enabled`, and runtime `provenance` block |
| `POST /api/v1/auth/token` | Public *(if auth enabled)* | OAuth2 password form login returning HS256 JWT (`TOKEN_MAX_FAILURES=5`, `TOKEN_LOCKOUT_SECONDS=60`) |
| `GET /api/v1/auth/me` | Any *(optional)* | Active `Principal` (`username`, `role`, `authenticated`) |
| `GET /api/v1/contracts/samples` | Open | Paginated/filterable metadata for the 240 synthetic contracts (`category`, `search`, `limit`, `offset`) |
| `GET /api/v1/contracts/samples/{sample_id}` | Open | Allowlisted full text and metadata for a corpus entry (`404` on traversal or unknown ID) |
| `POST /api/v1/contracts/samples/{sample_id}/analyze` | `analyst` / `admin` | Enqueue live pipeline job from a curated synthetic contract (`user_role`, `jurisdiction`) |
| `POST /api/v1/contracts/upload` | `analyst` / `admin` | Multipart upload (`.pdf`, `.docx`, `.txt`, `.md`; max `MAX_UPLOAD_MB`), returns `JobInfo` |
| `GET /api/v1/contracts/{contract_id}/summary` | Owner *(RLS)* | Returns `ContractSummary`, risk score breakdown, and `SCORE_CAVEAT` (`409` while running/failed) |
| `GET /api/v1/contracts/{contract_id}/clauses` | Owner *(RLS)* | Segmented `Clause` objects with taxonomy labels, extracted entities, and context bundles |
| `GET /api/v1/contracts/{contract_id}/obligations` | Owner *(RLS)* | Extracted `Obligation`, `Right`, `Prohibition`, and `Condition` objects |
| `GET /api/v1/contracts/{contract_id}/risks` | Owner *(RLS)* | Deduplicated `RiskFlag` findings with `EvidenceSpan` offsets and `CaseLawReference` pointers |
| `GET /api/v1/contracts/{contract_id}/nda-check` | Owner *(RLS)* | Document-level 17-hypothesis ContractNLI audit (`ContractNLICheckResponse`) |
| `GET /api/v1/jobs` | Owner *(RLS)* | List recent jobs merged from in-memory cache (`200` cap) + PostgreSQL |
| `GET /api/v1/jobs/{job_id}` | Owner *(RLS)* | Live job status, progress (`0.0–1.0`), message, and `AnalysisResult` |
| `GET /api/v1/graph/{contract_id}` | Owner *(RLS)* | Subgraph from Neo4j (`fetch_graph`), falling back to `_graph_from_result` in memory |

### Frontend OpenAPI Type Generation

```bash
curl -s http://127.0.0.1:8000/openapi.json -o frontend/openapi.json
npm --prefix frontend run generate:api
```

---

## Security, RBAC & Row-Level Isolation

Authentication is **disabled by default** (`AUTH_ENABLED=false`) so the local demo runs with zero configuration. When `AUTH_ENABLED=true`:

- **Production secret guard (`app/main.py`):** Refuses startup if `APP_ENV` is `production`, `prod`, or `staging` while `AUTH_SECRET_KEY` remains `"dev-insecure-secret-change-me"`.
- **Role hierarchy (`app/core/security.py`):** `viewer (1) < analyst (2) < admin (3)`. Analysis submission routes (`POST /contracts/upload`, `POST /contracts/samples/{sample_id}/analyze`) enforce `require_role("admin", "analyst")`.
- **Password hashing & tokens:** Uses `bcrypt` with fallback to `PBKDF2-HMAC-SHA256` (`260,000` iterations) and HS256 JWTs (`python-jose`).
- **Brute-force throttle (`app/api/routes_auth.py`):** `5` consecutive failed login attempts per username lock out that username for `60` seconds (`HTTP 429` with `Retry-After`). State is process-local in memory (suited for single-process deployments).
- **Row-level security (RLS):** Jobs and contracts carry the uploader's `owner`. Read endpoints return `HTTP 404` (rather than `403`) for other users' IDs so contract existence is not leaked.
- **Frontend token storage trade-off:** The Next.js UI stores bearer tokens in `localStorage` under `AUTH_STORAGE_KEY` (readable by page JS / XSS-exposed). The backend remains authoritative for authorization.

---

## Configuration Reference

### Backend (`app/core/config.py`, copy `.env.example` → `.env`)

All backend configuration is read through `app.core.config.get_settings()`.

| Variable | Default | Description |
| :--- | :--- | :--- |
| `APP_NAME` / `APP_ENV` | `"BharatContract AI"` / `"development"` | App metadata and environment mode (`production`/`staging` enforces JWT secret check) |
| `API_HOST` / `API_PORT` / `API_BASE_URL` | `0.0.0.0` / `8000` / `http://localhost:8000` | FastAPI listen address and base URL |
| `DATABASE_URL` | `postgresql://bharat:contractpass@localhost:5432/bharatcontract` | PostgreSQL connection URL |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis URL (reserved for future Celery queue workers) |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | `bolt://localhost:7687` / `neo4j` / `contractpass` | Neo4j graph store connection |
| `CORS_ORIGINS` | `["http://localhost:3000","http://127.0.0.1:3000","http://localhost:8000","http://127.0.0.1:8000"]` | Allowed cross-origin URLs (Next.js `/api/*` rewrite avoids CORS in dev) |
| `UPLOAD_DIR` / `MAX_UPLOAD_MB` | `./uploads` / `25` | Upload directory and per-file MiB cap |
| `DEFAULT_JURISDICTION` | `"India"` | Default statutory jurisdiction |
| `JOB_WORKER_COUNT` | `4` | Bounded `ThreadPoolExecutor` concurrency |
| `ENABLE_BACKGROUND_JOBS` | `true` | Enable async background job execution |
| `ENABLE_OCR_FALLBACK` | `true` | Trigger Tesseract OCR when extracted PDF page text `< 50` chars |
| `USE_RULE_BASED_CLASSIFIER` | `true` | Enable deterministic keyword + CUAD bank clause classification |
| `ENABLE_ML_ENCODER` | `false` | Enable `CLAUSE_MODEL`/`NER_MODEL` transformer inference (requires `[ml]`) |
| `ENABLE_OPENNYAI_NER` | `false` | Enable optional `en_legal_ner_trf` spaCy transformer enrichment |
| `ENABLE_CONTRACT_NLI` | `true` | Enable 17-hypothesis ContractNLI NDA evaluation |
| `CLAUSE_MODEL` / `NER_MODEL` | `law-ai/InLegalBERT` | HuggingFace domain transformer backbone |
| `INLEGALBERT_CHECKPOINT_DIR` | `./models/inlegalbert_clause` | Optional fine-tuned InLegalBERT sequence classification checkpoint |
| `OPENNYAI_NER_MODEL` | `en_legal_ner_trf` | OpenNyAI spaCy model identifier |
| `MODEL_CACHE_DIR` / `HF_HOME` | `./models` / `./models/hf` | Cache paths for `.joblib` and HuggingFace weights |
| `AUTH_ENABLED` | `false` | Toggle JWT bearer auth and per-owner RLS |
| `AUTH_SECRET_KEY` | `dev-insecure-secret-change-me` | HMAC secret for HS256 JWTs (**must change when exposed**) |
| `AUTH_TOKEN_EXPIRE_MINUTES` | `60` | Bearer token TTL in minutes |
| `AUTH_ADMIN_PASSWORD` | `admin` | Default seeded admin password when `AUTH_USERS` is unset |
| `AUTH_USERS` | `""` | JSON list of `{"username":..., "password":..., "role":"viewer\|analyst\|admin"}` |

### Frontend (`frontend/.env.example` → `frontend/.env.local`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `BACKEND_URL` | `http://127.0.0.1:8000` | FastAPI base URL used by `next.config.mjs` `/api/*` rewrite and `src/lib/server-fetch.ts` |
| `AUTH_ENABLED` | `false` | Mirrors backend auth availability to reveal login controls (backend stays authoritative via `/api/v1/auth/me`) |
| `AUTH_STORAGE_KEY` | `bharatcontract.token` | Browser `localStorage` key storing bearer token |

---

## Docker Compose Deployment

[docker/docker-compose.yml](../docker/docker-compose.yml) runs Neo4j, PostgreSQL, Redis, and the FastAPI API:

```bash
# Start databases + FastAPI API (:8000)
docker compose -f docker/docker-compose.yml up --build

# Or start backing databases only while developing locally
docker compose -f docker/docker-compose.yml up -d neo4j postgres redis
```

| Service | Container | Image / Build | Exposed Ports | Healthcheck |
| :--- | :--- | :--- | :--- | :--- |
| `neo4j` | `bharatcontract_neo4j` | `neo4j:5.18.0` (+ APOC) | `7474` (HTTP), `7687` (Bolt) | `cypher-shell 'RETURN 1'` |
| `postgres` | `bharatcontract_postgres` | `postgres:16` | `5432` | `pg_isready` |
| `redis` | `bharatcontract_redis` | `redis:7-alpine` | `6379` | `redis-cli ping` |
| `api` | `bharatcontract_api` | `docker/Dockerfile` (`uvicorn app.main:app`) | `8000` | `curl -fsS http://localhost:8000/healthz` |

Start the Next.js frontend separately (`npm --prefix frontend run dev` or `npm --prefix frontend run build && npm --prefix frontend run start`) with `BACKEND_URL` pointing to the API.

**Docker caveats:**

- `.dockerignore` excludes `data/processed/`, so containerized builds degrade cleanly without the CUAD keyword bank unless mounted at runtime; bundled `models/*.7z` archives are included.
- Default Compose settings run with `AUTH_ENABLED=false` on `0.0.0.0`. Enable auth and set a strong `AUTH_SECRET_KEY` before exposing ports externally.

---

## Developer CLI & Training Scripts (`scripts/`)

Run via `uv run python scripts/<name>.py` (after `uv sync --extra dev`), or `uv run --no-sync python scripts/<name>.py` to avoid re-syncing.

| Script | Purpose | Key Flags / Outputs |
| :--- | :--- | :--- |
| `scripts/run_demo.py` | Zero-infra CLI analysis on `data/raw/sample_msa.txt` | Prints JSON summary (parties, dates, governing law, seat, risks) |
| `scripts/generate_fake_contracts.py` | Generate 240 synthetic Indian contracts (`8 × 30`) | Writes `data/fake_contracts/<category>/*.txt` + `contracts_index.json` |
| `scripts/build_training_data.py` | Build split-safe CUAD/MAUD corpora + manifests | Writes `data/processed/*` + `*.manifest.json` (`--allow-whole-corpus` guarded) |
| `scripts/verify_provenance.py` | Fail-closed artifact & row-level lineage check | Exits `0` only if every manifest, source SHA-256, and allowed split verifies |
| `scripts/run_evaluation.py` | Run 17-case synthetic behavioral evaluation | Writes `reports/evaluations/synthetic_eval_results.{md,json}` |
| `scripts/run_benchmarks.py` | Run ContractNLI + LegalBench + OpenNyAI NER eval | `--contract-nli <json>`, `--legalbench <dir>`, `--out-dir <dir>` |
| `scripts/train_tfidf_classifier.py` | Retrain TF-IDF + LogisticRegression clause model | Packs `models/tfidf_classifier.joblib` / `.7z` from train-only rows |
| `scripts/train_risk_classifier.py` | Retrain weakly-supervised ML risk booster | `--limit 6000` → updates `models/risk_classifier.joblib` |
| `scripts/train_inlegalbert_classifier.py` | Fine-tune `law-ai/InLegalBERT` on verified train rows | `--corpus`, `--out-dir`, `--base-model`, `--epochs`, `--batch-size`, `--lr`, `--max-rows` |
| `scripts/eval_heldout.py` | Family-disjoint held-out CUAD evaluation | Evaluates rule-only vs hybrid on non-overlapping template families |
| `scripts/eval_rules_vs_hybrid.py` | Rules vs hybrid comparison reporting | Writes detailed markdown/JSON comparison reports |
| `scripts/check_evaluation_regression.py` | Guard against evaluation regressions | Compares current run against baseline JSON |
