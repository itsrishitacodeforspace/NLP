# Architecture & Pipeline Reference

BharatContract AI is built around a deterministic, explainable 8-stage pipeline orchestrated by [app/services/analyzer.py](../app/services/analyzer.py) with a Next.js 14 ("Redline") web frontend and optional PostgreSQL and Neo4j persistence.

---

## System Overview

```mermaid
flowchart TB
    Browser["Browser (http://localhost:3000)"]
    NextJS["Next.js 14 App Router ('Redline', frontend/)<br/>Same-origin rewrite: /api/:path* -> BACKEND_URL/api/:path*"]
    FastAPI["FastAPI Backend (http://127.0.0.1:8000, app/main.py)<br/>/api/v1/auth · /contracts · /jobs · /graph · /healthz"]
    Jobs["Job Pool (app/services/jobs.py)<br/>LRU-200 memory mirror + ThreadPoolExecutor"]
    Analyzer["8-Stage Orchestrator (app/services/analyzer.py)<br/>parse -> segment -> context -> classify -> NER -> obligations -> risk -> NLI"]
    PG["PostgreSQL 16 (Optional)<br/>contracts & jobs tables (JSON)"]
    Neo4j["Neo4j 5.18 (Optional)<br/>Contract / Party / Clause / Obligation / Risk"]
    MemFallback["In-Memory Fallback<br/>_graph_from_result & LRU-200 jobs"]

    Browser --> NextJS
    NextJS --> FastAPI
    FastAPI --> Jobs
    Jobs --> Analyzer
    Analyzer --> PG
    Analyzer --> Neo4j
    PG -. "unavailable (30s cooldown)" .-> MemFallback
    Neo4j -. "unavailable" .-> MemFallback
```

---

## 8-Stage Analysis Pipeline

### 1. Document Parsing & OCR (`app/services/parser.py`)

Supports **`.pdf`**, **`.docx`**, **`.txt`**, and **`.md`** files up to `MAX_UPLOAD_MB` (default **`25 MB`**).

- **PDF extraction chain:** Attempts `pdfplumber` first for structured digital text, falls back to `PyMuPDF` (`fitz`), and invokes Tesseract OCR (`pytesseract` + rendered `fitz` pixmaps) on pages returning fewer than `OCR_PAGE_CHAR_THRESHOLD = 50` characters when `ENABLE_OCR_FALLBACK=true`.
- **Input guardrails:**
  - `MAX_TOTAL_CHARS = 2_000_000`: soft ceiling against pathological memory usage.
  - `MIN_MEANINGFUL_CHARS = 200` and `MAX_BINARY_CHAR_RATIO = 0.30`: rejects scanned/unreadable PDFs (when OCR is unavailable) or binary files disguised as `.txt` with `DocumentParseError` / `UnsupportedFormatError`.
  - Records per-page extraction metadata (`native`, `ocr`, `docx`, `text`) so downstream `page_hint` values come strictly from source character offsets.

### 2. Clause Segmentation & Long-Clause Splitting (`app/services/segmenter.py`)

Splits cleaned text into ordered `Clause` objects while preserving strict slice integrity (`Clause.text == cleaned[char_start:char_end]`):

1. Detects hierarchical section numbers (`1.`, `1.1`, `Article II`, `Section 4`), capitalized headings, and annexure/schedule markers (`Schedule A`, `Annexure I`, `Exhibit B`).
2. Preserves leading preamble/recital text and stamps `page_hint` from page character ranges (never guessing a page if unlocated).
3. Sub-splits monolithic blocks exceeding `LONG_CLAUSE_CHARS = 2500` on paragraph boundaries (`parent_index` retained in clause metadata).

### 3. Cross-Reference & Definition Resolution (`nlp/context/resolver.py`)

Enriches each clause with a traceable, read-only context bundle before risk rules execute:

- **Cross-references:** Extracts references to clauses, sections, schedules, exhibits, annexures, and appendices (for example, `"Subject to Clause 7.4"`), resolving targets with status `resolved`, `missing`, or `ambiguous`.
- **Defined terms:** Captures `"Term" means / shall mean / refers to ...` definitions across the contract.
- **Precedence cues:** Flags phrases such as `notwithstanding`, `shall prevail`, `subject to`, and `overriding` as `STATUS_CANDIDATE`, passing `related_clause_texts` into cross-clause checks without suppressing human review.

### 4. Hybrid Clause Classification (26 Canonical Labels)

`nlp/taxonomy.py` defines `INTERNAL_LABELS` as the single source of truth shared across dataset builders, keyword banks, classical models, and transformer adapters:

| Domain Group | Canonical Internal Categories (`26`) |
| :--- | :--- |
| **Commercial & Finance** | `Payment Terms`, `Term and Renewal`, `Termination`, `Service Levels`, `Acceptance`, `Change Control` |
| **Liability & Risk Allocation** | `Indemnification`, `Limitation of Liability`, `Warranty`, `Insurance`, `Force Majeure` |
| **IP, Data & Competition** | `Confidentiality`, `Data Protection`, `Intellectual Property`, `Non-Compete / Non-Solicit`, `Assignment`, `Audit Rights` |
| **Governance & Structural** | `Governing Law`, `Dispute Resolution`, `Compliance`, `Notice`, `Definitions`, `Miscellaneous` |
| **Indian Statutory Extensions** | `Stamp Duty`, `TDS / GST`, `Arbitration Seat` |

**Classification cascade (`nlp/clause_classification/classifier.py`):**

1. **Deterministic rules + CUAD keyword bank:** Checks heading and body keywords across all 26 labels plus phrases loaded from `data/processed/cuad_keyword_bank.json` when present.
2. **TF-IDF + Logistic Regression (`models/tfidf_classifier.7z`):** Automatically unpacked via `py7zr` (`tfidf_model.py`) when rules do not fire confidently. Covers **14 of 26** categories trained from CUAD train-only rows; the remaining **12 categories** are rule-only.
3. **Optional InLegalBERT adapter (`classifier_ml.py`):** When `ENABLE_ML_ENCODER=true` and the `[ml]` extra is installed, loads a fine-tuned checkpoint from `INLEGALBERT_CHECKPOINT_DIR` (`models/inlegalbert_clause/`) or falls back to cosine similarity against prototypes embedded with `law-ai/InLegalBERT`. Never runs an untrained classification head.

**Cross-benchmark mappings (`nlp/taxonomy.py`):** Maps **41 CUAD categories**, **22 MAUD `text_type` classes**, LegalBench tasks (`unfair_tos`, `cuad_*`, `contract_nli_*`, `maud_*`, `contract_qa`), and **17 ContractNLI hypotheses** into `INTERNAL_LABELS`.

### 5. Indian Regulatory & OpenNyAI Legal NER

Dual-track entity extraction across `nlp/ner/ner.py` and `nlp/ner/indian_legal_ner.py`:

- **Regulatory & financial identifiers:** `CIN` (21-char Corporate Identity Number), `LLPIN`, `PAN`, `GSTIN` (15-char GST ID), `TAN`, `PAYMENT_AMOUNT` (INR / ₹ / Rs. / lakh / crore, USD, EUR, GBP), and `DATE` (Indian numeric, full month, abbreviated month, `FY YYYY-YYYY`).
- **Temporal & jurisdictional entities:** `NOTICE_PERIOD` (requires deontic cues like *within*, *at least*, *prior written notice*), `DURATION`, `TERM_DURATION`, `CURE_PERIOD`, `JURISDICTION_CITY` (50+ Indian commercial centres), `INDIAN_STATE` (major Indian states & UTs), `ARBITRATION_SEAT_INDIA`, and `ARBITRATION_SEAT_FOREIGN` (*Singapore*, *London*, *Dubai*, *Hong Kong*, *New York*, *Zurich*, etc.).
- **OpenNyAI-aligned offline legal NER (`indian_legal_ner.py`):** Emits `STATUTE` (Indian statutes + generic `Act/Code YYYY` regex), `PROVISION` (sections/articles/order-rule with statute linking), `COURT`, and `PRECEDENT` (*BALCO*, *BGS SGS Soma*, AIR/SCC citations).
- **Negation-aware statutory detectors:** `detect_stamp_duty_mention()` and `detect_tds_mention()` inspect a `_NEGATION_WINDOW_TOKENS = 6` window in the same sentence (`not`, `no`, `never`, `without`, `neither`, `nor`, `exempt`) so phrases like *"not executed on duly stamped paper"* do not suppress stamp-duty prompts.
- **Optional neural NER (`nlp/ner/ner_ml.py`):** Opt-in `en_legal_ner_trf` (`ENABLE_OPENNYAI_NER=true`) and HuggingFace token classification (`ENABLE_ML_ENCODER=true`) using `OPENNYAI_LABEL_MAP`; degrades cleanly when models are absent.

### 6. Deontic Obligation, Deadline & Cadence Extraction (`nlp/obligation_extraction/extractor.py`)

- **Deontic priority cascade:** `PROHIBITION` (`shall/may/must/will not`, `is prohibited from`) > `RIGHT` (`is entitled to`, `has the right to`, `reserves the right to`, `may/can`) > `OBLIGATION` (`shall`, `must`, `will`, `agrees to`, `is required to`, `undertakes to`).
- **Passive-voice agent recovery:** Extracts real obligors from passive constructions (for example, *"shall be encrypted by the Processor within twenty-four (24) hours"* recovers `subject="Processor"`).
- **Structured slots:** `subject`, `counterparty`, `action`, `object`, `condition`, normalized recurring `frequency` (`daily`, `weekly`, `monthly`, `quarterly`, `biannually`, `semiannually`, `annually`), `deadline_expression` (digits + written numbers), and `deadline_date`.

### 7. Rule-First Risk Engine & Scoring Formula

Implemented across `nlp/risk_scoring/rules.py`, `case_law.py`, `scorer.py`, and `risk_model.py`. See [evaluation-and-datasets.md](evaluation-and-datasets.md#risk-rule-catalog) for the full rule catalog.

Each severity maps to a fixed base weight: **`low` = 10**, **`medium` = 30**, **`high` = 55**, **`critical` = 85**.

```text
overall_risk_score = min(
    100.0,
    round(
        max_flag_score
        + min(20.0, max(0, total_flags - 1) * 2.0)
        + min(10.0, sum(severity_weight(flag) for flag in flags) / 100.0),
        1,
    ),
)
```

Risk bands: **Low** (`0–25.9`), **Medium** (`26–50.9`), **High** (`51–75.9`), **Critical** (`>= 76`).

- All component terms (`top`, `volume`, `severity_mass`, `cap_adjustment`, `findings_by_severity`) are stored on `ContractSummary.risk_score_breakdown`.
- Every summary carries `SCORE_CAVEAT`: *"Score is a prioritization aid derived from rule findings and their severities, not a probability and not a legal assessment."*
- The bundled `models/risk_classifier.7z` runs **only** on clauses with no rule hit, emitting `ML_RISK_001` with `source="model"` and `evidence_status="unverified"` (capped at medium severity).

### 8. Document-Level ContractNLI NDA Verification (`nlp/nli/contract_nli.py`)

Runs automatically when a contract looks like an NDA (`ENABLE_CONTRACT_NLI=true`) and on demand via `GET /api/v1/contracts/{contract_id}/nda-check`. Evaluates 17 hypotheses aligned with Stanford NLP's [ContractNLI](https://github.com/stanfordnlp/contract-nli) taxonomy, emitting `entailment`, `contradiction`, or `not_mentioned` with verbatim `EvidenceSpan` offsets. See [evaluation-and-datasets.md](evaluation-and-datasets.md#contractnli-17-hypotheses) for the complete list.

---

## Core Design Invariants

1. **Zero-infrastructure graceful degradation:** Neo4j, PostgreSQL, Redis, PyTorch/Transformers, `opennyai`, and Tesseract OCR are all optional.
2. **Exact verbatim evidence grounding (`EvidenceSpan`):** Clause-level findings bind to character offsets inside `Clause.text` (`locator="clause_text"`). Contract-wide findings explicitly mark `evidence_status="unverified"` and `search_scope`.
3. **Unverified legal pointers:** Every curated citation in `nlp/risk_scoring/case_law.py` carries `verified_on: null` and a `verify_note` warning users to confirm against primary text.
4. **No false score precision:** Scores expose their additive term breakdown plus `SCORE_CAVEAT`.
5. **Provenance separated from accuracy:** Runtime lineage checks (`PROVENANCE_VERIFIED`, `PROVENANCE_UNVERIFIED`, `PROVENANCE_ABSENT`) state where bytes came from, never predictive validity.

---

## Persistence & Graph Schema

### PostgreSQL 16 (`app/db/postgres.py`)

SQLAlchemy 2.0 ORM tables created automatically on first connection (with runtime `ALTER TABLE ... ADD COLUMN IF NOT EXISTS owner` backfill):

- **`contracts`**: `contract_id` (PK), `title`, `file_name`, `contract_type`, `owner`, `status`, `overall_risk_score`, `overall_risk_level`, `payload` (JSON), `created_at`, `updated_at`.
- **`jobs`**: `job_id` (PK), `contract_id` (indexed), `owner` (indexed), `status`, `progress`, `message`, `result` (full serialized `AnalysisResult` JSON), `error`, `created_at`, `finished_at`.

Failed DB probes cache a 30-second cooldown so outages never block uploads.

### Neo4j 5.18 (`app/db/queries.py`)

Idempotent `MERGE`-based property graph written after each analysis:

- **Node labels:** `Contract`, `Party`, `Clause`, `Obligation`, `Risk`
- **Relationships:**
  - `(Contract)-[:HAS_PARTY]->(Party)`
  - `(Contract)-[:HAS_CLAUSE]->(Clause)`
  - `(Clause)-[:IMPOSES]->(Obligation)`
  - `(Clause)-[:TRIGGERS]->(Risk)`

---

## Graceful Degradation Matrix

| Missing Dependency | Runtime Behaviour |
| :--- | :--- |
| **PostgreSQL down / unconfigured** | `postgres_available()` caches outage cooldown (30s); jobs and contract views remain queryable via the in-memory `MAX_IN_MEMORY_JOBS = 200` mirror |
| **Neo4j down / unconfigured** | Graph writes log a warning; `GET /api/v1/graph/{contract_id}` synthesizes nodes and edges in memory via `_graph_from_result` |
| **PyTorch / Transformers absent (`[ml]`)** | `classifier_ml.py` and `ner_ml.py` no-op cleanly; rules + bundled TF-IDF (`py7zr`) + offline OpenNyAI regex NER remain active |
| **Tesseract / `pdfplumber` failures** | Falls back to `PyMuPDF`; raises structured `DocumentParseError` when text falls below minimum quality thresholds (200 chars) |
| **`data/processed/` absent** | Rule classifier continues using built-in rules (CUAD keyword bank omitted) |

---

## Packaging Note: Root-Level Duplicate Packages

The repository root contains byte-level mirrors of several `nlp/` modules (`clause_classification/`, `context/`, `datasets/`, `evaluation/`, `ner/`, `obligation_extraction/`, `risk_scoring/`, `provenance.py`, `taxonomy.py`). Because `pyproject.toml` packages only `["app", "nlp"]`, `docker/Dockerfile` uses `COPY . .` with `PYTHONPATH=/app` so top-level imports inside container builds still resolve.

- **Always edit modules under `nlp/*`**, never the root duplicates directly.
- `tests/test_no_stale_duplicates.py` enforces byte identity (with explicit exemptions documented in that file).
