# BharatContract AI

**Rule-first legal contract analysis tuned for Indian commercial law and cross-border agreements.** Parse PDF, DOCX, TXT, or Markdown contracts, classify clauses, extract obligations and Indian statutory identifiers, flag risks with exact clause-text evidence, and audit NDAs against Stanford ContractNLI hypotheses.

[![CI](https://github.com/itsrishitacodeforspace/NLP/actions/workflows/ci.yml/badge.svg)](https://github.com/itsrishitacodeforspace/NLP/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%E2%80%933.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-%3E%3D0.110-009688)
![Next.js](https://img.shields.io/badge/Next.js-14.2-black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![Neo4j](https://img.shields.io/badge/Neo4j-5.18-018bff)
![Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)

![BharatContract AI contract review workspace](docs/assets/screenshots/03-review.png)

*Split-pane contract review ("Redline") showing highlighted evidence spans, detected legal entities, and an unverified case-law citation panel on the bundled synthetic MSA.*

---

## What It Does

Reviewing commercial agreements in India involves checking repetitive boilerplate alongside jurisdiction-specific traps: missing stamp duty wording, TDS withholding gaps, post-employment non-compete clauses under Section 27 of the Indian Contract Act, direct-loss indemnity gaps under Section 124, and foreign arbitration seats paired with domestic venues (*BALCO* / *BGS SGS Soma*).

BharatContract AI automates the first-pass review without hiding behind opaque LLM summaries:

- **Parses and segments contracts** (`.pdf`, `.docx`, `.txt`, `.md`) with optional Tesseract OCR fallback and character-offset provenance.
- **Classifies clauses** into 26 canonical categories using deterministic rules, a CUAD-derived keyword bank, a bundled TF-IDF model (14 of 26 labels), and an optional `InLegalBERT` adapter.
- **Extracts Indian regulatory & legal entities** (`CIN`, `LLPIN`, `PAN`, `GSTIN`, `TAN`, INR amounts, arbitration seats, plus offline `STATUTE`, `PROVISION`, `COURT`, and `PRECEDENT` spans).
- **Extracts obligations, rights, prohibitions, and deadlines** with passive-voice obligor recovery and `.ics` calendar export.
- **Flags risks with rule-first explainability** using 18+ triggers, verbatim `EvidenceSpan` offsets inside `Clause.text`, an additive score breakdown, and an optional weakly-supervised ML recall booster (`ML_RISK_001`).
- **Audits NDAs against 17 Stanford ContractNLI hypotheses** (`entailment`, `contradiction`, `not_mentioned`) with quoted clause evidence.
- **Runs with zero external infrastructure** — PostgreSQL, Neo4j, Redis, PyTorch/Transformers, and Tesseract are all optional and degrade gracefully in memory.

### What Not to Expect

- This is **not** legal advice, a compliance certification, or a substitute for a qualified Indian advocate.
- Case-law and statutory pointers are abbreviated educational references marked `verified_on: null`; they have not been verified against primary reporters.
- The bundled TF-IDF and risk-booster models were trained on US CUAD contracts (not Indian contracts) and are explicitly flagged as such in `/healthz` and runtime warnings.
- It does not perform LLM redlining or autonomous negotiation.

**[Jump to Quick Start](#quick-start)** · **[Architecture](docs/architecture.md)** · **[API & Config](docs/api-and-configuration.md)** · **[Evaluation & Datasets](docs/evaluation-and-datasets.md)**

---

## Screenshots

All screenshots were captured from the live FastAPI + Next.js 14 application using bundled synthetic agreements (`data/raw/` and `data/fake_contracts/`).

| | |
| :---: | :---: |
| ![Redline Home](docs/assets/screenshots/01-home.png)<br>**Home & Upload** — Drag-and-drop uploader, 4 quick-pick samples, statutory check summary, and recent analyses. | ![Synthetic Corpus Explorer](docs/assets/screenshots/02-corpus.png)<br>**Synthetic Corpus (`/corpus`)** — 240 generated Indian commercial contracts across 8 categories with live search, preview pane, and one-click analysis. |
| ![Risk Analytics Dashboard](docs/assets/screenshots/04-risks.png)<br>**Risk Dashboard** — Overall risk gauge, additive score breakdown, severity donut, category counts, heatmap, and local review checklist. | ![ContractNLI Audit](docs/assets/screenshots/05-nda-audit.png)<br>**ContractNLI NDA Audit** — 17 confidentiality hypotheses scored as entailed, contradicted, or not mentioned with quoted clause spans. |

![Obligation Tracker](docs/assets/screenshots/06-obligations.png)

*Per-contract obligation tracker showing extracted duties, prohibitions, rights, relative deadlines (`30 days`, `10 days`), source-clause deep links, and `.ics` export state (enabled when definite calendar dates exist).*

---

## Architecture Overview

```mermaid
flowchart TB
    Browser["Browser (:3000)"]
    UI["Next.js 14 App Router ('Redline')<br/>/api/:path* rewrite -> BACKEND_URL"]
    API["FastAPI Backend (:8000)<br/>/api/v1/auth · /contracts · /jobs · /graph · /healthz"]
    Pool["Job Pool (LRU-200 + ThreadPoolExecutor)"]
    Pipe["8-Stage Pipeline (app/services/analyzer.py)"]
    PG["PostgreSQL 16 (optional)"]
    Neo4j["Neo4j 5.18 (optional)"]
    Mem["In-Memory Fallback"]

    Browser --> UI --> API --> Pool --> Pipe
    Pipe --> PG
    Pipe --> Neo4j
    PG -. "unavailable" .-> Mem
    Neo4j -. "unavailable" .-> Mem
```

Every contract passes through the same ordered pipeline inside `app/services/analyzer.py`:

```mermaid
flowchart LR
    S1["1. Parse & OCR"] --> S2["2. Segment"]
    S2 --> S3["3. Context &<br/>Cross-Refs"]
    S3 --> S4["4. Classify<br/>(26 labels)"]
    S4 --> S5["5. Legal &<br/>Indian NER"]
    S5 --> S6["6. Obligations<br/>& Deadlines"]
    S6 --> S7["7. Risk Rules<br/>& Score"]
    S7 --> S8["8. ContractNLI<br/>(17 NDA checks)"]
```

See [docs/architecture.md](docs/architecture.md) for module-level details, the scoring formula, persistence schemas, graceful degradation matrix, and the Docker packaging note on root-level duplicate packages.

---

## Quick Start

**Prerequisites:** Python **3.10–3.12**, [`uv`](https://docs.astral.sh/uv/), and **Node.js >= 18.17**. *(PostgreSQL, Neo4j, Redis, PyTorch, and Tesseract are optional.)*

### 1. Install Dependencies

```bash
git clone https://github.com/itsrishitacodeforspace/NLP.git
cd NLP

# Backend + dev tools
uv sync --extra dev

# Next.js 14 "Redline" frontend
npm --prefix frontend install
```

Optional extras:

- Heavy ML stack (`torch`, `transformers` for `law-ai/InLegalBERT`): `uv sync --extra dev --extra ml`
- spaCy English pipeline: `uv run python -m spacy download en_core_web_sm`
- Tesseract OCR engine (scanned-PDF fallback; Windows: `winget install UB-Mannheim.TesseractOCR`, then add `C:\Program Files\Tesseract-OCR` to `PATH`)

### 2. Start Backend & Frontend (Zero External Databases Required)

```bash
# Terminal 1 — FastAPI API (:8000)
uv run python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Next.js 14 frontend (:3000)
npm --prefix frontend run dev
```

Open:

- **Web UI:** http://localhost:3000 (Corpus Explorer at http://localhost:3000/corpus)
- **OpenAPI / Swagger UI:** http://localhost:8000/docs
- **Health & Provenance:** http://localhost:8000/healthz

> **Windows Notes:**
> - If you pass `--no-project` to `uv run`, invoke scripts as modules (`python -m scripts.verify_provenance`) or set `PYTHONPATH=.` so the repository root is on `sys.path`.
> - If `NODE_ENV=production` is set machine-wide, `npm install` omits devDependencies and `next dev` fails compiling Tailwind CSS (`ModuleParseError` on `@tailwind`). Override per command (`NODE_ENV=development` for `dev`/`test`), leave `NODE_ENV` unset for `build`, and do not run `npm run build` while `npm run dev` shares `frontend/.next`.

### 3. CLI Demo (Backend Only)

Run the full pipeline directly on the bundled synthetic MSA (`data/raw/sample_msa.txt`) without starting a server:

```bash
uv run python scripts/run_demo.py
```

---

## Example Workflow

1. Open http://localhost:3000 and pick one of the four built-in sample agreements (or visit `/corpus` to search all 240 synthetic contracts).
2. Click **Analyze**. The UI tracks background job status (`Queued → Parsing → Analyzing → Persisting → Done`) via `/api/v1/jobs/{job_id}`.
3. Inspect the **Review & Clauses** view (`/contracts/{id}/review`) to jump between highlighted findings, click detected legal entity chips (`STATUTE`, `PROVISION`, `COURT`, `PRECEDENT`, `GSTIN`, `CIN`), and review unverified case-law pointers.
4. Switch tabs to **Risk Analytics** (score breakdown, severity distribution, heatmap), **Obligations** (table, timeline, `.ics` export), **ContractNLI Audit** (17 NDA checks), or **Knowledge Graph** (`/graph`).
5. Use `/compare` to diff two analysed agreements client-side across clauses, risks, and obligations.

---

## Supported Formats & Optional Integrations

| Component | Default (Zero-Infra) | Optional Upgrade |
| :--- | :--- | :--- |
| **Documents** | `.pdf` (`pdfplumber` / `PyMuPDF`), `.docx`, `.txt`, `.md` | Tesseract OCR fallback (`ENABLE_OCR_FALLBACK=true`) for scanned PDFs (`< 50` chars/page) |
| **Clause Classifier** | Deterministic rules + CUAD keyword bank + bundled `tfidf_classifier.7z` | `law-ai/InLegalBERT` checkpoint (`ENABLE_ML_ENCODER=true`, `[ml]` extra) |
| **Legal NER** | Regex Indian identifiers + offline OpenNyAI-aligned legal NER | `en_legal_ner_trf` (`ENABLE_OPENNYAI_NER=true`) / HF token classifier |
| **Storage & Graph** | In-memory LRU-200 job mirror & `_graph_from_result` fallback | PostgreSQL 16 (`DATABASE_URL`) + Neo4j 5.18 (`NEO4J_URI`) via Docker Compose |
| **Auth** | Disabled (`AUTH_ENABLED=false`, open local demo) | HS256 JWT bearer tokens, RBAC (`viewer < analyst < admin`), owner-scoped `404` RLS |

For full `.env` variables, REST endpoints, Docker Compose services, and CLI scripts, see [docs/api-and-configuration.md](docs/api-and-configuration.md).

---

## Datasets, Provenance & Evaluation

The project strictly separates **artifact lineage** (where training bytes came from), **software-behaviour checks**, and **held-out empirical scores**.

- **Datasets integrated:** CUAD v1 (41 labels), MAUD (22 `text_type` classes), Stanford ContractNLI (17 NDA hypotheses), LegalBench task loader (`unfair_tos`, `cuad_*`, `contract_nli_*`, `maud_*`, `contract_qa`), and OpenNyAI label maps.
- **Synthetic corpus:** 240 fictional Indian commercial contracts (`8` categories × `30`) under `data/fake_contracts/` indexed for `/corpus`.
- **Provenance verification:** `data/processed/*.manifest.json` pins SHA-256 hashes and split identity (`internal-partition-consistency`; `upstream_authenticated: false`). Bundled `models/*.7z` archives carry status `train-only-verified` (retrained from CUAD `split=train`, 9,278 rows).

### Headline Evaluation Numbers

| Evaluation | Scope & Dataset | Result | Report |
| :--- | :--- | :--- | :--- |
| **Clause classification (held-out)** | 95 family-disjoint US CUAD test docs (`5,039` rows; 14 mapped classes) | `rule-only`: Acc@1 `0.1840`, Macro-F1 `0.1314`<br>`hybrid`: Acc@1 `0.4009`, Macro-F1 `0.4034` | [heldout_family_disjoint_20261103.md](reports/evaluations/heldout_family_disjoint_20261103.md) |
| **ML risk-booster delta** | In-distribution CUAD train sample (`n=300` docs; booster off vs on) | `+63` `ML_RISK_001` findings (`0` redundant); `60/300` doc scores changed | [risk_booster_delta_20261103.md](reports/evaluations/risk_booster_delta_20261103.md) |
| **Pipeline behaviour suite** | 17 synthetic edge cases (`analyse_bytes`) | `17 / 17` passing, `0` regressions (software check, not legal accuracy) | [synthetic_eval_results.md](reports/evaluations/synthetic_eval_results.md) |
| **Multi-benchmark sanity checks** | `local-synthetic` internal fixtures | ContractNLI `18/18`, LegalBench `8/8`, OpenNyAI NER `1.0000` F1 | [benchmarks_report.md](reports/evaluations/benchmarks_report.md) |

Full methodology, dataset tables, the 18+ risk rule catalog, and the 17 ContractNLI hypotheses live in [docs/evaluation-and-datasets.md](docs/evaluation-and-datasets.md).

---

## Testing

### Backend

```bash
uv run ruff check nlp app tests
uv run python scripts/verify_provenance.py
uv run pytest -q
```

### Frontend

```bash
npm --prefix frontend run typecheck    # TypeScript tsc --noEmit
npm --prefix frontend run lint         # ESLint (next lint)
npm --prefix frontend test             # Vitest unit tests (set RUN_REAL_BACKEND=1 for live probes)
npm --prefix frontend run build        # Production Next.js build
```

Playwright end-to-end tests are available via `RUN_E2E_BACKEND=1 npm --prefix frontend run e2e` against running `:8000` and `:3000` servers.

---

## Limitations & Known Constraints

- **US-trained ML models on an Indian-law tool:** The bundled TF-IDF clause model and risk booster are trained on US CUAD contracts covering **14 of 26** taxonomy categories; the remaining 12 (including Indian-specific labels like `Stamp Duty`, `TDS / GST`, and `Arbitration Seat`) are rule-only.
- **No external benchmark numbers yet:** ContractNLI, LegalBench, and OpenNyAI NER metrics in `reports/evaluations/benchmarks_report.md` come from `local-synthetic` fixtures. Pass upstream dataset files to `scripts/run_benchmarks.py` for external measurement.
- **Unverified citations:** All curated statutory/case-law entries in `nlp/risk_scoring/case_law.py` have `verified_on: null`.
- **Auth & token trade-offs:** `AUTH_ENABLED` defaults to `false`; login rate-limiting is process-local in memory; the frontend stores bearer tokens in `localStorage` (XSS-exposed).
- **Coarse job progress:** Backend job progress reports discrete stage milestones (`0.1 → 0.7 → 0.85 → 1.0`).
- **Docker exclusions & root mirrors:** `.dockerignore` excludes `data/processed/` (omitting the CUAD keyword bank unless mounted). Root-level mirrors of `nlp/*` exist for flat `PYTHONPATH=/app` container builds — always edit under `nlp/*`.
- **No `LICENSE` file:** This repository currently has no license file at its root. Until the maintainers choose and add a license, default copyright rules apply and reuse terms are not explicitly granted.

---

## Where Things Live

If you want to explore the code, here is where the main pieces sit:

- **Backend API (`app/`):** The FastAPI server, routes, auth/RBAC, background job runner, database connectors (PostgreSQL and Neo4j), and the pipeline orchestrator.
- **NLP Pipeline (`nlp/`):** Clause classification, cross-reference resolution, Indian regulatory and OpenNyAI-aligned NER, obligation extraction, rule-based risk scoring, ContractNLI checks, provenance verification, and the shared 26-label taxonomy.
- **Web Frontend (`frontend/`):** The Next.js 14 ("Redline") interface along with its Vitest unit tests and Playwright end-to-end specs.
- **Sample Data & Corpora (`data/`):** Six bundled sample contracts (`raw/`), 240 generated synthetic Indian contracts (`fake_contracts/`), source CUAD/MAUD datasets (`datasets/`), and generated train-only files with SHA-256 manifests (`processed/`).
- **Models (`models/`):** The bundled TF-IDF clause classifier and risk-booster archives alongside `PROVENANCE_STATUS.json`.
- **Scripts & Tests (`scripts/`, `tests/`):** Helper CLIs for demos, corpus generation, provenance checks, training, and evaluation, plus the pytest suites.
- **Infrastructure & Docs (`docker/`, `docs/`, `reports/`):** Docker Compose setup, deeper technical guides, application screenshots, and saved evaluation reports.

---

## Contributing & Security

- See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, checks, and repository conventions.
- See [SECURITY.md](SECURITY.md) for vulnerability reporting and current security trade-offs.
- Architectural checklist and coding rules live in [plan.md](plan.md) and [AGENTS.md](AGENTS.md).

## Legal Disclaimer

**BharatContract AI provides automated contract analysis strictly for informational purposes and does not constitute legal advice.** Risk scores are ordinal prioritization heuristics derived from rule triggers — never probabilities or compliance verdicts. Always have a qualified Indian advocate or legal counsel review agreements before signing or relying on them.

---

*Built during our 5th semester for the NLP course by [KumarSrinidhi](https://github.com/KumarSrinidhi) and [itsrishitacodeforspace](https://github.com/itsrishitacodeforspace).*
