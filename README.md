# BharatContract AI

> **Explainable legal contract intelligence tuned for Indian commercial law and cross-border agreements** — automated clause taxonomy, dual-track entity extraction, obligation deadline tracking, statutory risk detection, and Stanford ContractNLI confidentiality auditing before you sign.

![CI](https://github.com/itsrishitacodeforspace/NLP/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%E2%80%933.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688)
![Next.js](https://img.shields.io/badge/Next.js-14.2-black)
![Neo4j](https://img.shields.io/badge/Neo4j-5.18-018bff)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)

---

## Table of Contents

1. [Core Capabilities & Engineering Invariants](#core-capabilities--engineering-invariants)
2. [System Architecture](#system-architecture)
3. [8-Stage Analysis & NLP Pipeline](#8-stage-analysis--nlp-pipeline)
   - [Stage 1 — Document Parsing & OCR](#stage-1--document-parsing--ocr-appservicesparserpy)
   - [Stage 2 — Clause Segmentation & Long-Clause Splitting](#stage-2--clause-segmentation--long-clause-splitting-appservicessegmenterpy)
   - [Stage 3 — Cross-Reference & Definition Resolution](#stage-3--cross-reference--definition-resolution-nlpcontextresolverpy)
   - [Stage 4 — Hybrid Clause Classification (26 Canonical Labels)](#stage-4--hybrid-clause-classification-26-canonical-labels)
   - [Stage 5 — Indian Regulatory & OpenNyAI Legal NER](#stage-5--indian-regulatory--opennyai-legal-ner)
   - [Stage 6 — Deontic Obligation, Deadline & Cadence Extraction](#stage-6--deontic-obligation-deadline--cadence-extraction)
   - [Stage 7 — Rule-First Risk Engine, Scoring Formula & Legal Citations](#stage-7--rule-first-risk-engine-scoring-formula--legal-citations)
   - [Stage 8 — Document-Level ContractNLI NDA Verification (17 Hypotheses)](#stage-8--document-level-contractnli-nda-verification-17-hypotheses)
4. [Web Frontend — Next.js 14 "Redline" (`frontend/`)](#web-frontend--nextjs-14-redline-frontend)
5. [REST API Reference (`/api/v1`)](#rest-api-reference-apiv1)
6. [Persistence & Graph Schema (PostgreSQL + Neo4j)](#persistence--graph-schema-postgresql--neo4j)
7. [Security, RBAC & Row-Level Isolation](#security-rbac--row-level-isolation)
8. [Datasets, 240 Synthetic Contracts, Provenance & Benchmarks](#datasets-240-synthetic-contracts-provenance--benchmarks)
9. [Quick Start & Development Setup](#quick-start--development-setup)
10. [Configuration Reference (`.env`)](#configuration-reference-env)
11. [Developer CLI & Training Scripts (`scripts/`)](#developer-cli--training-scripts-scripts)
12. [Docker Deployment](#docker-deployment)
13. [Graceful Degradation Matrix](#graceful-degradation-matrix)
14. [Testing & Continuous Integration](#testing--continuous-integration)
15. [Repository Structure](#repository-structure)
16. [Disclaimer & Governance](#disclaimer--governance)

---

## Core Capabilities & Engineering Invariants

BharatContract AI combines a deterministic Indian statutory playbook with curated ML recall boosters and a high-contrast editorial **Next.js 14 ("Redline")** review workspace. Unlike opaque LLM wrappers, the core architecture enforces five strict design invariants:

1. **Zero-Infrastructure Graceful Degradation:** Neo4j, PostgreSQL, Redis, PyTorch/Transformers, `opennyai`, and Tesseract OCR are all optional at runtime. With only Python and Node.js installed, uploads execute in bounded background threads, graph snapshots rebuild on demand from job results, and all NLP modules operate offline.
2. **Exact Verbatim Evidence Grounding (`EvidenceSpan`):** Clause-level risk flags and ContractNLI hypothesis verdicts bind to exact character offsets (`char_start`, `char_end`) inside `Clause.text` (`locator="clause_text"`). Contract-wide findings (such as missing mandatory clauses) explicitly report `evidence_status="unverified"` and `search_scope` rather than fabricating snippets.
3. **Honest Statutory & Case-Law Pointers:** Every curated authority in [nlp/risk_scoring/case_law.py](nlp/risk_scoring/case_law.py) surfaces `verified_on: null` and an explicit unverified notice (`CaseLawReference.verify_note`) so the interface never presents abbreviated pointers as primary legal research.
4. **No False Score Precision:** Overall contract risk scores (`0–100`) expose their exact mathematical term decomposition (`risk_score_breakdown`: `top`, `volume`, `severity_mass`, `cap_adjustment`) alongside a mandatory `SCORE_CAVEAT`.
5. **Strict Provenance vs. Predictive Validity Separation:** Generated training datasets (`data/processed/*.manifest.json`) and bundled classifiers (`models/PROVENANCE_STATUS.json`) expose machine-readable lineage tokens in logs, analysis warnings, and `/healthz` (`PROVENANCE_VERIFIED`, `PROVENANCE_UNVERIFIED`, `PROVENANCE_ABSENT`). Lineage verification checks *where bytes came from*, never real-world accuracy.

---

## System Architecture

```
Browser (http://localhost:3000)
   │
   │ Same-origin fetch -> Next.js rewrite (/api/:path* -> BACKEND_URL/api/:path*)
   ▼
Next.js 14 App Router ("Redline", frontend/)
   │ Home · Corpus (240) · Review · Risks · Obligations · ContractNLI Audit · Graph · Compare
   │
   ▼
FastAPI Server (http://127.0.0.1:8000, app/main.py)
   ├── Routes: /api/v1/auth · /api/v1/contracts · /api/v1/jobs · /api/v1/graph · /healthz
   ├── Auth/RBAC: JWT HS256 bearer auth + per-user lockout + row-level owner filtering (optional)
   ├── Job Pool: app/services/jobs.py (in-memory LRU-200 mirror + bounded ThreadPoolExecutor)
   │
   ▼
Orchestrator: app/services/analyzer.py (analyse_path / analyse_bytes)
   ├── 1. Parser        (pdfplumber -> PyMuPDF -> Tesseract OCR / python-docx / UTF-8 text)
   ├── 2. Segmenter     (numbered headings + long-clause sub-splitting > 2,500 chars)
   ├── 3. Context       (cross-reference & schedule resolution + defined terms + precedence cues)
   ├── 4. Classifier    (26-class rules + CUAD keyword bank -> TF-IDF -> optional InLegalBERT)
   ├── 5. NER           (Indian regex CIN/PAN/GSTIN/TAN + OpenNyAI STATUTE/PROVISION/COURT/PRECEDENT)
   ├── 6. Obligations   (prohibition > right > obligation + deadlines + cadence + passive agent)
   ├── 7. Risk Engine   (18+ explainable rule triggers + ML_RISK_001 recall booster + score_contract)
   └── 8. ContractNLI   (17 confidentiality hypotheses on NDAs with verbatim EvidenceSpans)
   │
   ├──► PostgreSQL 16 (contracts + jobs tables, JSON payloads/results, owner column)
   └──► Neo4j 5.18   (Contract -> Clause -> Obligation / Risk + Party graph + indexes)
```

---

## 8-Stage Analysis & NLP Pipeline

### Stage 1 — Document Parsing & OCR (`app/services/parser.py`)
Supports **`.pdf`**, **`.docx`**, **`.txt`**, and **`.md`** files up to `MAX_UPLOAD_MB` (default **`25 MB`**).

- **PDF Extraction Strategy:** Attempts `pdfplumber` first for structured digital text, falls back to `PyMuPDF` (`fitz`), and automatically invokes Tesseract OCR (`pytesseract` + rendered `fitz` pixmaps) on any page returning fewer than `OCR_PAGE_CHAR_THRESHOLD = 50` characters when `ENABLE_OCR_FALLBACK=true`.
- **Guardrails & Sanity Caps:**
  - `MAX_TOTAL_CHARS = 2_000_000`: soft character ceiling preventing pathological memory spikes.
  - `MIN_MEANINGFUL_CHARS = 200` and `MAX_BINARY_CHAR_RATIO = 0.30`: rejects scanned/unreadable PDFs (when OCR is unavailable) or binary files mislabeled as `.txt` with `DocumentParseError` / `UnsupportedFormatError`.
  - Records exact per-page extraction metadata (`native`, `ocr`, `docx`, `text`) so downstream clause `page_hint` values come strictly from source character offsets.

### Stage 2 — Clause Segmentation & Long-Clause Splitting (`app/services/segmenter.py`)
Segments cleaned text (`clean_text`) into ordered `Clause` objects while maintaining strict slice integrity (`Clause.text == cleaned[char_start:char_end]`):

1. Detects hierarchical section numbers (`1.`, `1.1`, `Article II`, `Section 4`, capitalized headings, and annexure/schedule markers such as `Schedule A`, `Annexure I`, `Exhibit B`).
2. Preserves leading preamble/recital text and stamps `page_hint` from page character ranges (never guessing a page if unlocated).
3. Sub-splits monolithic blocks exceeding `LONG_CLAUSE_CHARS = 2500` by paragraph boundaries (`parent_index` retained in clause metadata).

### Stage 3 — Cross-Reference & Definition Resolution (`nlp/context/resolver.py`)
Enriches each clause with a traceable read-only context bundle prior to risk evaluation:

- **Cross-References:** Extracts mentions of clauses, sections, schedules, exhibits, annexures, and appendices (e.g., `"Subject to Clause 7.4"`), resolving targets against parsed document indexes with status `resolved`, `missing`, or `ambiguous`.
- **Defined Terms:** Captures `"Term" means / shall mean / refers to ...` definitions across the contract.
- **Precedence Cues:** Flags keywords such as `notwithstanding`, `shall prevail`, `subject to`, and `overriding` as `STATUS_CANDIDATE`, supplying `related_clause_texts` to cross-clause risk checks without suppressing human review.

### Stage 4 — Hybrid Clause Classification (26 Canonical Labels)
Defined once in `nlp/taxonomy.py` (`INTERNAL_LABELS`) so dataset builders, keyword banks, classical classifiers, and transformers remain strictly synchronized:

| Domain Group | Canonical Internal Categories (`26`) |
| :--- | :--- |
| **Commercial & Finance** | `Payment Terms`, `Term and Renewal`, `Termination`, `Service Levels`, `Acceptance`, `Change Control` |
| **Liability & Risk Allocation** | `Indemnification`, `Limitation of Liability`, `Warranty`, `Insurance`, `Force Majeure` |
| **IP, Data & Competition** | `Confidentiality`, `Data Protection`, `Intellectual Property`, `Non-Compete / Non-Solicit`, `Assignment`, `Audit Rights` |
| **Governance & Structural** | `Governing Law`, `Dispute Resolution`, `Compliance`, `Notice`, `Definitions`, `Miscellaneous` |
| **Indian Statutory Extensions** | `Stamp Duty`, `TDS / GST`, `Arbitration Seat` |

**Classification Cascade (`nlp/clause_classification/classifier.py`):**
1. **Deterministic Rules + CUAD Keyword Bank:** Evaluates heading and body keywords across all 26 labels plus phrases auto-loaded from `data/processed/cuad_keyword_bank.json`.
2. **TF-IDF + Logistic Regression Fallback (`models/tfidf_classifier.7z`):** Automatically unpacked via `py7zr` (`tfidf_model.py`) when rules do not fire confidently.
3. **Optional InLegalBERT Adapter (`classifier_ml.py`):** When `ENABLE_ML_ENCODER=true` and optional `[ml]` dependencies are installed, loads a fine-tuned sequence-classification checkpoint at `INLEGALBERT_CHECKPOINT_DIR` (`models/inlegalbert_clause/`) or falls back to cosine similarity against category prototypes embedded with `law-ai/InLegalBERT` (never running untrained random classification heads).

**Cross-Benchmark Mapping (`nlp/taxonomy.py`):** Maps all **41 CUAD categories**, **22 MAUD `text_type` classes**, LegalBench tasks (`unfair_tos`, `cuad_*`, `contract_nli_*`, `maud_*`, `contract_qa`), and all **17 ContractNLI hypotheses** into `INTERNAL_LABELS`.

### Stage 5 — Indian Regulatory & OpenNyAI Legal NER
Dual-track extraction in `nlp/ner/ner.py` + `nlp/ner/indian_legal_ner.py`:

- **Indian Regulatory & Financial Identifiers:** `CIN` (21-char Corporate Identity Number), `LLPIN`, `PAN`, `GSTIN` (15-char GST ID), `TAN`, `PAYMENT_AMOUNT` (INR / ₹ / Rs. / lakh / crore, USD, EUR, GBP), `DATE` (Indian numeric, full month, abbreviated month, `FY YYYY-YYYY`).
- **Temporal & Jurisdictional Entities:** `NOTICE_PERIOD` (requires deontic cues like *within*, *at least*, *prior written notice*), `DURATION`, `TERM_DURATION`, `CURE_PERIOD`, `JURISDICTION_CITY` (50+ Indian commercial centres), `INDIAN_STATE` (all major Indian states & UTs), `ARBITRATION_SEAT_INDIA`, and `ARBITRATION_SEAT_FOREIGN` (*Singapore*, *London*, *Dubai*, *Hong Kong*, *New York*, *Zurich*, etc.).
- **OpenNyAI-Aligned Legal NER (`indian_legal_ner.py`):** Offline extractor emitting `STATUTE` (45+ Indian statutes + generic `Act/Code YYYY` regex, e.g., *Indian Contract Act, 1872*, *Digital Personal Data Protection Act, 2023*, *Arbitration and Conciliation Act, 1996*), `PROVISION` (*Sections/Articles/Order-Rule* with statute linking), `COURT`, and `PRECEDENT` (*BALCO*, *BGS SGS Soma*, AIR/SCC citations).
- **Negation-Aware Statutory Detectors:** `detect_stamp_duty_mention()` and `detect_tds_mention()` inspect a `_NEGATION_WINDOW_TOKENS = 6` window in the same sentence (`not`, `no`, `never`, `without`, `neither`, `nor`, `exempt`) so phrases like *"not executed on duly stamped paper"* do not suppress stamp-duty warnings.
- **Optional Neural NER Enrichment (`nlp/ner/ner_ml.py`):** Supports opt-in `en_legal_ner_trf` (`ENABLE_OPENNYAI_NER=true`) and HuggingFace token classification (`ENABLE_ML_ENCODER=true`) using `OPENNYAI_LABEL_MAP` without crashing if models are absent.

### Stage 6 — Deontic Obligation, Deadline & Cadence Extraction
Implemented in `nlp/obligation_extraction/extractor.py`:

- **Deontic Priority Cascade:** `PROHIBITION` (`shall/may/must/will not`, `is prohibited from`) > `RIGHT` (`is entitled to`, `has the right to`, `reserves the right to`, `may/can`) > `OBLIGATION` (`shall`, `must`, `will`, `agrees to`, `is required to`, `undertakes to`).
- **Passive-Voice Agent Recovery:** Extracts real obligors from passive constructions (e.g., *"shall be encrypted by the Processor within twenty-four (24) hours"* recovers `subject="Processor"`).
- **Structured Slot Parsing:** Extracts `subject`, `counterparty`, `action`, `object`, `condition`, normalized recurring `frequency` (`daily`, `weekly`, `monthly`, `quarterly`, `biannually`, `semiannually`, `annually`), explicit `deadline_expression` (digits + written numbers like *thirty (30) days* / *twenty-four hours*), and `deadline_date`.

### Stage 7 — Rule-First Risk Engine, Scoring Formula & Legal Citations
Implemented across `nlp/risk_scoring/rules.py`, `case_law.py`, `scorer.py`, and `risk_model.py`:

#### Complete Playbook Rule Catalog (`18` Core Rule Triggers + Mandatory Clause & ML Checks)

| Rule ID | Name | Typical Severity | Scope & Trigger Summary | Curated Authority (`CASE_LAW`) |
| :--- | :--- | :--- | :--- | :--- |
| `RISK_LIABILITY_001` | Uncapped liability | Critical | Clause states unlimited / uncapped liability or removes caps | *Brojo Nath Ganguly*, (1986) 3 SCC 156; *ONGC v. Saw Pipes*, (2003) 5 SCC 705 |
| `RISK_LIABILITY_002` | Missing liability cap | High | Liability clause exposes party without stating an explicit monetary cap | *ONGC Ltd. v. Saw Pipes Ltd.*, (2003) 5 SCC 705 (ICA s. 74) |
| `RISK_CONFLICT_001` | Contradictory liability caps | High | Cross-clause conflict (e.g. one clause caps liability while another declares it unlimited) | Cross-clause contradiction detector |
| `RISK_TERM_001` | One-sided termination for convenience | High | Unilateral convenience termination without mutual notice/cure rights | Indian Contract Act, 1872, ss. 10, 23 & 27 |
| `RISK_RENEWAL_001` | Automatic renewal | High / Medium | Evergreen renewal (calibrated down to Medium when adequate notice like 60 days is present) | Commercial lock-in review prompt |
| `RISK_INDEMNITY_001` | Broad indemnification | High | Indemnifies "any and all claims from any cause whatsoever" including own acts | *Gajanan Moreshwar*, AIR 1942 Bom 302 |
| `RISK_ARB_001` | Arbitration seat/venue mismatch | High | Foreign arbitration seat (e.g. Singapore/London) with domestic venue/law | *BALCO*, (2012) 9 SCC 552; *BGS SGS Soma*, (2020) 4 SCC 234; Arb. Act ss. 2(2), 20 |
| `RISK_GOV_001` | Foreign governing law in domestic contract | High | Foreign law selected for an Indian-jurisdiction contract | Indian Contract Act, 1872, s. 28 (forum restraint caveat) |
| `RISK_UNFAIR_MOD_001` | Unilateral modification without notice | High | LegalBench `unfair_tos`-aligned rule flagging unilateral amendment terms | Indian Contract Act s. 10 & Consumer Protection Act, 2019 s. 2(46) |
| `RISK_DATA_MISSING` | Missing data protection clause | High | Personal data/information referenced without DP/breach allocation | Digital Personal Data Protection Act, 2023, s. 8(6) & s. 33 |
| `MISSING_CLAUSE_*` | Missing mandatory clauses | High | Contract lacks `Governing Law`, `Termination`, or `Limitation of Liability` | Document-wide phrase & annexure search (`unverified` evidence status) |
| `RISK_DATA_001` | Tight breach-notification window | Medium | ≤ 24h security/personal-data breach notification SLA | Digital Personal Data Protection Act, 2023, s. 8(6) |
| `RISK_STAMP_001` | Stamp duty language not detected | Medium | Prompt to confirm stamp duty / e-stamp / franking (runs once per contract) | Indian Stamp Act, 1899 ss. 33, 35; *Hindustan Steel*, (1969) 1 SCC 597 |
| `RISK_S124_001` | Indemnity may not cover direct losses | Medium | Indemnity lacks explicit direct/first-party loss coverage under s. 124 | Indian Contract Act ss. 124–125; *Gajanan Moreshwar*, AIR 1942 Bom 302 |
| `RISK_NONCOMPETE_001` | Post-employment non-compete unenforceable | Medium | Restrictive post-termination covenant under s. 27 ICA | Indian Contract Act, 1872, s. 27 |
| `RISK_NDA_001` | NDA missing confidentiality carve-outs | Medium | Non-disclosure agreement lacks public-domain or independent-dev exceptions | Indian Contract Act s. 27 & Confidentiality Principles |
| `RISK_DISPUTE_001` | Silent on dispute resolution | Medium | No arbitration or exclusive court forum clause found | Arbitration & Conciliation Act, 1996 / CPC 1908 ss. 5–6 |
| `RISK_TDS_001` | TDS language not detected | Low | Service/vendor payment agreement without explicit s. 194C/J withholding wording | Income Tax Act, 1961, ss. 194C / 194J, 201 & 40(a)(ia) |
| `ML_RISK_001` | Weakly-supervised ML recall booster | Up to Medium | Bundled `models/risk_classifier.7z` runs ONLY on unflagged clauses (`source="model"`, `unverified`) | Recall booster — no standalone authority |

#### Explainable Scoring Formula (`nlp/risk_scoring/scorer.py`)
Each severity maps to a fixed base weight: **`low` = 10**, **`medium` = 30**, **`high` = 55**, **`critical` = 85**.

```text
overall_risk_score = min(
    100.0,
    round(
        max_flag_score
        + min(20.0, max(0, total_flags - 1) * 2.0)
        + min(10.0, sum(severity_weight(flag) for flag in flags) / 100.0),
        1
    )
)
```

Risk levels: **Low** (`0–25.9`), **Medium** (`26–50.9`), **High** (`51–75.9`), **Critical** (`>= 76`).
All component terms (`top`, `volume`, `severity_mass`, `cap_adjustment`, `findings_by_severity`) are stored on `ContractSummary.risk_score_breakdown`.

### Stage 8 — Document-Level ContractNLI NDA Verification (17 Hypotheses)
Implemented in `nlp/nli/contract_nli.py` (`evaluate_contract_nli`), aligned with Stanford NLP's [ContractNLI](https://github.com/stanfordnlp/contract-nli) benchmark. Evaluates documents automatically when classified/titled as an NDA (`looks_like_nda` when `ENABLE_CONTRACT_NLI=true`) and on demand via `GET /api/v1/contracts/{contract_id}/nda-check`. Each hypothesis emits `entailment`, `contradiction`, or `not_mentioned` with verbatim clause evidence spans:

| ID | Short Description | Taxonomy Category | Hypothesis Summary |
| :--- | :--- | :--- | :--- |
| `nda-1` | Explicit identification | Confidentiality | Confidential Information shall be expressly marked/designated |
| `nda-2` | Permissible internal copies | Confidentiality | Receiving Party may make necessary internal copies |
| `nda-3` | Verbally conveyed information | Confidentiality | Oral disclosures qualify as Confidential Information |
| `nda-4` | Limited use | Confidentiality | Use restricted solely to the stated Purpose |
| `nda-5` | No reverse engineering | Intellectual Property | Prohibits reverse engineering, decompiling, or disassembling |
| `nda-6` | Sharing with representatives | Confidentiality | Permits sharing with employees/advisors on need-to-know basis |
| `nda-7` | Notice on compelled disclosure | Confidentiality | Requires prior notice before legally compelled disclosure |
| `nda-8` | Public domain exclusion | Confidentiality | Excludes information entering the public domain without breach |
| `nda-9` | Prior knowledge exclusion | Confidentiality | Excludes information already known prior to disclosure |
| `nda-10` | Independent development exclusion | Confidentiality | Excludes information independently developed without reference |
| `nda-11` | Return or destruction | Confidentiality | Requires return or destruction upon request/termination |
| `nda-12` | No license or IP grant | Intellectual Property | Grants no license or intellectual property rights |
| `nda-13` | Survival of obligations | Term and Renewal | Confidentiality obligations survive termination/expiration |
| `nda-14` | Non-solicitation of employees | Non-Compete / Non-Solicit | Prohibits soliciting Disclosing Party personnel |
| `nda-15` | Confidentiality of existence | Confidentiality | Existence and discussions of Agreement remain confidential |
| `nda-16` | No warranty as to accuracy | Warranty | Confidential Information provided "as is" without accuracy warranty |
| `nda-17` | No obligation to transact | Miscellaneous | Agreement creates no binding obligation to enter a transaction |

---

## Web Frontend — Next.js 14 "Redline" (`frontend/`)

A dedicated App Router workspace (`React 18`, `TypeScript`, `Tailwind CSS`, `TanStack React Query v5`, `Recharts`, `@xyflow/react`) designed around editorial legal typography (`Fraunces` serif headings, `IBM Plex Sans` prose, `IBM Plex Mono` statutory marks) and same-origin API proxying (`/api/:path*` → `BACKEND_URL/api/:path*`, defaulting to `http://127.0.0.1:8000`).

| Route | View & Interactive Capabilities |
| :--- | :--- |
| `/` (`Home`) | Drag-and-drop uploader (`.pdf`, `.docx`, `.txt`, `.md`), 4 instant quick-pick contracts (*MSA Singapore Seat*, *Employment §27 Non-Compete*, *SaaS DPDP Act 2023*, *Mutual NDA ContractNLI*), statutory engine overview, and live recent analyses index |
| `/upload` | Standalone contract upload workspace with party-side (`Customer`, `Provider`, `Employer`, `Employee`, `Vendor`, `Buyer`, `Seller`, `Neutral`) & contract-type selector |
| `/corpus` | **240 Synthetic Contracts Library** (`GET /api/v1/contracts/samples`): filter by 8 categories (`30` contracts each), live search by city/party/seat, toggle uncapped liability & auto-renew filters, read full document previews, and trigger 1-click live analysis |
| `/jobs/[jobId]` | Live pipeline stage tracker (`Queued` → `Parsing` → `Analyzing` → `Persisting` → `Done`) with automatic cache invalidation & hand-off to review |
| `/contracts` | Register of all completed analyses with risk badges, clause counts, and timestamps |
| `/contracts/[contractId]/review` | Split-pane document reader (`ClauseDocument`) + sticky `FindingDetail` inspector, inline highlight spans, keyboard navigation (`↑`/`↓`/`Home`/`End`), clickable OpenNyAI/Indian entity signal chips (`STATUTE`, `PROVISION`, `COURT`, `PRECEDENT`, `CIN`, `GSTIN`), and unverified case-law callouts |
| `/contracts/[contractId]/risks` | Recharts severity donut & category bar charts, `ScoreBreakdownCard`, `CategoryHeatmap`, interactive review checklist, and statutory compliance indicators |
| `/contracts/[contractId]/obligations` & `/obligations` | Cross-contract and per-contract obligation tables, deadline timelines, filter controls, and `.ics` iCalendar download (`buildObligationsIcs`) |
| `/contracts/[contractId]/nda` | **ContractNLI 17-Hypothesis Audit** with Entailed / Contradicted / Not Mentioned tallies, verdict filters, counsel notes, and quoted clause evidence |
| `/graph` | Interactive `@xyflow/react` knowledge graph explorer (`?contract=<id>` deep-link supported) visualizing `Contract`, `Clause`, `Obligation`, and `Risk` nodes & edges |
| `/compare` | Client-side two-agreement clause redline diffing, risk divergence, obligation comparison, and cross-contract conflict hints |
| `/login` | Bearer authentication screen surfaced when backend `AUTH_ENABLED=true` |

---

## REST API Reference (`/api/v1`)

All routes except `/` and `/healthz` are mounted under `/api/v1` (interactive OpenAPI Swagger docs at `/docs`, machine-readable schema synced to `frontend/openapi.json` → `frontend/src/types/api.ts`).

| Method & Path | Auth Role | Purpose |
| :--- | :--- | :--- |
| `GET /` | Public | API name, version, docs, health, and auth token URLs |
| `GET /healthz` | Public | API status, Neo4j availability probe, `env`, `auth_enabled`, and runtime `provenance` block |
| `POST /api/v1/auth/token` | Public *(if auth enabled)* | OAuth2 password form login returning HS256 JWT (`TOKEN_MAX_FAILURES=5`, `TOKEN_LOCKOUT_SECONDS=60`) |
| `GET /api/v1/auth/me` | Any *(optional)* | Active `Principal` (`username`, `role`, `authenticated`) |
| `GET /api/v1/contracts/samples` | Open | Paginated/filterable metadata for the **240 synthetic contracts** (`category`, `search`, `limit`, `offset`) |
| `GET /api/v1/contracts/samples/{sample_id}` | Open | Allowlisted full text & metadata for a corpus entry (`404` on traversal/unknown ID) |
| `POST /api/v1/contracts/samples/{sample_id}/analyze` | `analyst` / `admin` | Enqueue live pipeline job from a curated synthetic contract (`user_role`, `jurisdiction`) |
| `POST /api/v1/contracts/upload` | `analyst` / `admin` | Multipart upload (`.pdf`, `.docx`, `.txt`, `.md`; max `MAX_UPLOAD_MB`), returns `JobInfo` |
| `GET /api/v1/contracts/{contract_id}/summary` | Owner *(RLS)* | Returns `ContractSummary`, risk score breakdown, top 5 risks, and `SCORE_CAVEAT` (`409` while running) |
| `GET /api/v1/contracts/{contract_id}/clauses` | Owner *(RLS)* | All segmented `Clause` objects with taxonomy labels, extracted entities, and context bundles |
| `GET /api/v1/contracts/{contract_id}/obligations` | Owner *(RLS)* | All extracted `Obligation`, `Right`, `Prohibition`, and `Condition` objects |
| `GET /api/v1/contracts/{contract_id}/risks` | Owner *(RLS)* | All deduplicated `RiskFlag` findings with `EvidenceSpan` offsets and `CaseLawReference` pointers |
| `GET /api/v1/contracts/{contract_id}/nda-check` | Owner *(RLS)* | Document-level **17-hypothesis ContractNLI audit** (`ContractNLICheckResponse`) |
| `GET /api/v1/jobs` | Owner *(RLS)* | List recent jobs merged from in-memory cache (`200` cap) + PostgreSQL |
| `GET /api/v1/jobs/{job_id}` | Owner *(RLS)* | Live job status, progress (`0.0–1.0`), message, and `AnalysisResult` |
| `GET /api/v1/graph/{contract_id}` | Owner *(RLS)* | Subgraph from Neo4j (`fetch_graph`), falling back transparently to `_graph_from_result` in memory |

---

## Persistence & Graph Schema (PostgreSQL + Neo4j)

### PostgreSQL (`app/db/postgres.py`)
SQLAlchemy 2.0 ORM tables created automatically on first DB connection (including runtime `ALTER TABLE ... ADD COLUMN IF NOT EXISTS owner` backfill):
- **`contracts`**: `contract_id` (PK), `title`, `file_name`, `contract_type`, `owner`, `status`, `overall_risk_score`, `overall_risk_level`, `payload` (JSON), `created_at`, `updated_at`.
- **`jobs`**: `job_id` (PK), `contract_id` (indexed), `owner` (indexed), `status`, `progress`, `message`, `result` (full serialized `AnalysisResult` JSON), `error`, `created_at`, `finished_at`.
- Failed database probes cache an availability cooldown (`30s`) so outages never block live uploads.

### Neo4j 5.18 (`app/db/queries.py`)
Idempotent `MERGE`-based property graph written on each completed analysis:
- **Node Labels:** `Contract`, `Party`, `Clause`, `Obligation`, `Risk`
- **Relationships:**
  - `(Contract)-[:HAS_PARTY]->(Party)`
  - `(Contract)-[:HAS_CLAUSE]->(Clause)`
  - `(Clause)-[:IMPOSES]->(Obligation)`
  - `(Clause)-[:TRIGGERS]->(Risk)`

---

## Security, RBAC & Row-Level Isolation

Authentication is **disabled by default** (`AUTH_ENABLED=false`, treating callers as open local demo mode). When `AUTH_ENABLED=true`:

- **Production Secret Guard (`app/main.py`):** Refuses startup if `APP_ENV` is `production`, `prod`, or `staging` while `AUTH_SECRET_KEY` remains the shipped development default.
- **Role Hierarchy (`app/core/security.py`):** `viewer (1) < analyst (2) < admin (3)`. Analysis submission routes (`POST /contracts/upload`, `POST /contracts/samples/{sample_id}/analyze`) enforce `require_role("admin", "analyst")`.
- **Credential Hardening:** Uses `bcrypt` with automatic fallback to `PBKDF2-HMAC-SHA256` (`260,000` iterations) and HS256 JWTs (`python-jose`).
- **Brute-Force Throttle (`routes_auth.py`):** `5` consecutive failed login attempts (`TOKEN_MAX_FAILURES`) lock out the username for `60` seconds (`HTTP 429` with `Retry-After` header).
- **Row-Level Security (RLS):** Every analysis & job carries the uploader's `owner`. Read endpoints (`contracts`, `jobs`, `graph`) return **`HTTP 404`** (rather than `403`) for other users' IDs so contract existence is never leaked.

---

## Datasets, 240 Synthetic Contracts, Provenance & Benchmarks

### 1. Public Research Corpora (`nlp/datasets/`)
| Dataset | Module | Integration Scope |
| :--- | :--- | :--- |
| **CUAD v1** *(Contract Understanding Atticus Dataset)* | `nlp/datasets/cuad.py` | **41** categories mapped to `INTERNAL_LABELS`; train-split-only extraction into `data/processed/cuad_examples.jsonl` (`22,450` rows) & `cuad_keyword_bank.json` |
| **MAUD** *(Merger Agreement Understanding Dataset)* | `nlp/datasets/maud.py` | **22** `text_type` classes + question hints mapped to `INTERNAL_LABELS`; train/dev extraction into `maud_examples.jsonl` (`32,580` rows) |
| **Stanford ContractNLI** | `nlp/datasets/contract_nli.py` + `nlp/nli/contract_nli.py` | Loader for upstream `stanfordnlp/contract-nli` JSON schema + runtime **17-hypothesis** evidence-bound NLI engine |
| **HazyResearch LegalBench** | `nlp/datasets/legalbench.py` | Task loader supporting `cuad_*`, `contract_nli_*`, `maud_*`, `contract_qa`, and `unfair_tos` TSV splits + `RISK_UNFAIR_MOD_001` rule |
| **OpenNyAI / InLegalBERT** | `nlp/ner/indian_legal_ner.py`, `classifier_ml.py` | 4 offline Indian legal NER classes (`STATUTE`, `PROVISION`, `COURT`, `PRECEDENT`), opt-in `en_legal_ner_trf`, and `law-ai/InLegalBERT` transformer backbone |

### 2. Synthetic Indian Commercial Corpus (`240` Contracts)
Generated reproducibly via `scripts/generate_fake_contracts.py` into `data/fake_contracts/<category>/` with structured metadata indexed in `data/fake_contracts/contracts_index.json` (served live in `/corpus`):
- **`MSA`** (Master Services Agreements) — `30` contracts
- **`NDA`** (Mutual Non-Disclosure Agreements) — `30` contracts
- **`Employment`** (Executive & Staff Agreements, testing §27 ICA non-competes) — `30` contracts
- **`Vendor`** (Procurement & Supply Chain Agreements, GST/TDS/SLA) — `30` contracts
- **`Lease`** (Commercial Office & Facility Leases, stamp duty & lock-in) — `30` contracts
- **`Service`** (SaaS & Managed Cloud Agreements, DPDP Act 2023) — `30` contracts
- **`SPA`** (Share Purchase Agreements, reps/warranties & closing conditions) — `30` contracts
- **`Consulting`** (Strategic Advisory Agreements, IP & termination) — `30` contracts

Each entry indexes `sample_id`, `title`, `category`, `party_1`, `party_2`, `effective_date`, `city`, `state`, `has_uncapped_liability`, `auto_renew`, `arbitration_seat`, `arbitration_venue`, `governing_law`, and `clause_count`.

### 3. Artifact Provenance & Data Lineage (`nlp/provenance.py`, `scripts/verify_provenance.py`)
Every file generated under `data/processed/` ships alongside `<artifact>.manifest.json` pinned by SHA-256 hash and split identity (`nlp/datasets/splits.py`):
- Source hashes are validated for **internal partition consistency** (`upstream_authenticated: false` in `models/PROVENANCE_STATUS.json`).
- Bundled classifier archives (`models/tfidf_classifier.7z`, `models/risk_classifier.7z`) carry status `train-only-verified` (retrained exclusively from manifest-verified `split=train` rows of `data/processed/clause_classifier.csv`). Because `train-only-verified` is strictly a lineage statement (not full upstream verification or accuracy proof), runtime warnings and `/healthz` surface explicit `PROVENANCE_UNVERIFIED[...;status=train-only-verified]` tokens.
- Run the fail-closed provenance gate anytime:
  ```bash
  uv run --no-project python scripts/verify_provenance.py
  # Verifies clause_classifier.csv (9,278 train rows), cuad_keyword_bank.json,
  # cuad_examples.jsonl (22,450 rows), maud_examples.jsonl (32,580 rows),
  # unified_examples.jsonl (55,030 rows) -> exits 0 on 0 failures.
  ```

### 4. Recorded Benchmark & Evaluation Reports (`reports/evaluations/`)
- **Pipeline Synthetic Evaluation (`reports/evaluations/synthetic_eval_results.md`):** **`17 / 17` synthetic edge cases passing** (`0` known limitations failing, `0` regressions) covering uncapped liability, auto-renewal calibration, passive-voice obligations, cross-reference cap resolution (`Clause 7.4`), negated stamp/TDS phrases, and evidence-integrity invariants (`model_findings_are_unverified`, `clause_rule_findings_have_direct_span`, `contract_level_findings_are_scoped_unverified`).
- **Multi-Benchmark Report (`reports/evaluations/benchmarks_report.md`):** Running `scripts/run_benchmarks.py` without external dataset paths runs deterministic **`local-synthetic`** sanity checks (`ContractNLI`: 2 docs / 18 pairs, 100.0% acc, `1.0000` macro F1 & Evidence IoU; `LegalBench`: 8/8 examples; `OpenNyAI_NER`: `1.0000` P/R/F1, `3/3` provision-statute links). Pass `--contract-nli` and `--legalbench` to evaluate against external upstream splits.

---

## Quick Start & Development Setup

**Prerequisites:** Python **3.10–3.12**, [`uv`](https://docs.astral.sh/uv/), and **Node.js >= 18.17**. *(Neo4j, PostgreSQL, Redis, PyTorch, and Tesseract are optional.)*

### 1. Install Dependencies
```bash
# Core API + NLP + dev tools
uv sync --extra dev

# Optional heavy ML extra (PyTorch, Transformers for InLegalBERT / DeBERTa)
# uv sync --extra dev --extra ml

# Optional spaCy English pipeline
# uv run --no-project python -m spacy download en_core_web_sm

# Optional Tesseract OCR engine (scanned-PDF fallback; Windows: UB Mannheim build)
# winget install UB-Mannheim.TesseractOCR
# then add "C:\Program Files\Tesseract-OCR" to PATH (pytesseract finds it via PATH)

# Next.js 14 "Redline" web frontend
cd frontend && npm install && cd ..
```

> **Windows Note:** Always invoke Python commands via `uv run --no-project python -m <module>` (for example `uv run --no-project python -m uvicorn app.main:app` or `-m pytest`) to avoid `uv` script-trampoline canonicalization errors.

> **Windows `NODE_ENV` Note:** If `NODE_ENV=production` is set machine-wide, `npm install` silently omits devDependencies and `next dev` fails to compile Tailwind CSS (`ModuleParseError` on `@tailwind`). Override per command: `set NODE_ENV=development&& npm run dev` (and `npm run test`), and leave `NODE_ENV` **unset** for `npm run build` (forcing `development` there mixes dev/prod React runtimes and breaks prerendering). Never run `npm run build` while `npm run dev` is running — both share `frontend/.next` and the build will corrupt the dev server's chunks (`Cannot find module './<chunk>.js'`).

### 2. Run Backend + Web Frontend (Zero Infrastructure Needed)
```bash
# Terminal 1 — FastAPI backend (:8000)
uv run --no-project python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Next.js 14 Redline frontend (:3000)
cd frontend && npm run dev
```
Open:
- **Redline Web UI:** http://localhost:3000 (Corpus Explorer at http://localhost:3000/corpus)
- **FastAPI Interactive Docs:** http://localhost:8000/docs
- **Health & Provenance Endpoint:** http://localhost:8000/healthz

### 3. Rebuild Training Data / Regenerate Synthetic Contracts
```bash
# Rebuild train-only processed corpora + manifests under data/processed/
uv run --no-project python scripts/build_training_data.py
uv run --no-project python scripts/verify_provenance.py

# Regenerate all 240 synthetic contracts under data/fake_contracts/
uv run --no-project python scripts/generate_fake_contracts.py
```

### 4. Regenerate Frontend TypeScript Types from FastAPI OpenAPI Schema
```bash
curl -s http://127.0.0.1:8000/openapi.json -o frontend/openapi.json
npm --prefix frontend run generate:api
```

---

## Configuration Reference (`.env`)

### Backend Settings (`app/core/config.py`, copy `.env.example` → `.env`)
All runtime config is loaded solely through `app.core.config.get_settings()` (never raw `os.environ` outside that module).

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `APP_NAME` / `APP_ENV` | `"BharatContract AI"` / `"development"` | Application metadata & environment mode (`production`/`staging` enforces JWT secret check) |
| `API_HOST` / `API_PORT` / `API_BASE_URL` | `0.0.0.0` / `8000` / `http://localhost:8000` | FastAPI listen address and base URL |
| `DATABASE_URL` | `postgresql://bharat:contractpass@localhost:5432/bharatcontract` | PostgreSQL connection URL |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis URL (reserved for future Celery queue workers) |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | `bolt://localhost:7687` / `neo4j` / `contractpass` | Neo4j graph store connection |
| `CORS_ORIGINS` | `["http://localhost:3000","http://127.0.0.1:3000","http://localhost:8000","http://127.0.0.1:8000"]` | Allowed cross-origin URLs (Next.js `/api/*` dev rewrite avoids CORS automatically) |
| `UPLOAD_DIR` / `MAX_UPLOAD_MB` | `./uploads` / `25` | Upload scratch path & per-file MiB limit |
| `DEFAULT_JURISDICTION` | `"India"` | Default statutory jurisdiction |
| `JOB_WORKER_COUNT` | `4` | Bounded `ThreadPoolExecutor` concurrency for analysis jobs |
| `ENABLE_BACKGROUND_JOBS` | `true` | Enable async job queue execution |
| `ENABLE_OCR_FALLBACK` | `true` | Trigger Tesseract OCR when extracted PDF page text `< 50` chars |
| `USE_RULE_BASED_CLASSIFIER` | `true` | Enable deterministic keyword + CUAD bank clause classification |
| `ENABLE_ML_ENCODER` | `false` | Enable `CLAUSE_MODEL`/`NER_MODEL` (`law-ai/InLegalBERT`) transformer inference (requires `[ml]`) |
| `ENABLE_OPENNYAI_NER` | `false` | Enable optional `en_legal_ner_trf` spaCy transformer enrichment |
| `ENABLE_CONTRACT_NLI` | `true` | Enable 17-hypothesis ContractNLI NDA evaluation |
| `CLAUSE_MODEL` / `NER_MODEL` | `law-ai/InLegalBERT` | HuggingFace domain transformer backbone |
| `INLEGALBERT_CHECKPOINT_DIR` | `./models/inlegalbert_clause` | Optional fine-tuned InLegalBERT sequence classification checkpoint path |
| `OPENNYAI_NER_MODEL` | `en_legal_ner_trf` | OpenNyAI spaCy model identifier |
| `MODEL_CACHE_DIR` / `HF_HOME` | `./models` / `./models/hf` | Cache directories for `.joblib` and HuggingFace weights |
| `AUTH_ENABLED` | `false` | Toggle JWT bearer auth & per-owner RLS |
| `AUTH_SECRET_KEY` | `dev-insecure-secret-change-me` | HMAC secret for HS256 JWTs (**must change in production**) |
| `AUTH_TOKEN_EXPIRE_MINUTES` | `60` | Bearer token TTL in minutes |
| `AUTH_ADMIN_PASSWORD` | `admin` | Default seeded admin password when `AUTH_USERS` is unset |
| `AUTH_USERS` | `""` | JSON list of `{"username":..., "password":..., "role":"viewer\|analyst\|admin"}` |

### Frontend Settings (`frontend/.env.example` → `frontend/.env.local`)

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `BACKEND_URL` | `http://127.0.0.1:8000` | FastAPI base URL used by `next.config.mjs` `/api/*` rewrite & `src/lib/server-fetch.ts` |
| `AUTH_ENABLED` | `false` | Mirrors backend auth availability to reveal login controls (backend remains authoritative via `/api/v1/auth/me`) |
| `AUTH_STORAGE_KEY` | `bharatcontract.token` | Browser `localStorage` key storing bearer token |

---

## Developer CLI & Training Scripts (`scripts/`)

| Command | Purpose | Key Flags / Outputs |
| :--- | :--- | :--- |
| `uv run --no-project python scripts/run_demo.py` | Run zero-infra CLI analysis on bundled sample MSA | Prints JSON summary (parties, dates, governing law, seat, risks, counts) |
| `uv run --no-project python scripts/generate_fake_contracts.py` | Build 240 synthetic Indian contracts (`8 × 30`) | Writes `data/fake_contracts/<category>/*.txt` + `contracts_index.json` |
| `uv run --no-project python scripts/build_training_data.py` | Build split-safe CUAD/MAUD corpora + manifests | Writes `data/processed/*` + `*.manifest.json` (`--allow-whole-corpus` guarded) |
| `uv run --no-project python scripts/verify_provenance.py` | Fail-closed artifact & row-level lineage gate | Exits `0` only if every manifest, source SHA-256, and allowed split verifies |
| `uv run --no-project python scripts/run_evaluation.py` | Execute `17`-case synthetic behavioral suite | Writes `reports/evaluations/synthetic_eval_results.{md,json}` |
| `uv run --no-project python scripts/run_benchmarks.py` | Run ContractNLI + LegalBench + OpenNyAI NER eval | Flags: `--contract-nli <json>`, `--legalbench <dir>`, `--out-dir <dir>` |
| `uv run --no-project python scripts/train_tfidf_classifier.py` | Retrain TF-IDF + LogisticRegression clause model | Packs `models/tfidf_classifier.joblib` / `.7z` from train-only rows |
| `uv run --no-project python scripts/train_risk_classifier.py` | Retrain weakly-supervised ML risk booster | Options: `--limit 6000` → updates `models/risk_classifier.joblib` |
| `uv run --no-project python scripts/train_inlegalbert_classifier.py` | Fine-tune `law-ai/InLegalBERT` on verified train rows | Flags: `--corpus`, `--out-dir`, `--base-model`, `--epochs`, `--batch-size`, `--lr`, `--max-rows` |

---

## Docker Deployment

The Compose definition at [docker/docker-compose.yml](docker/docker-compose.yml) runs Neo4j, PostgreSQL, Redis, and the FastAPI backend:

```bash
# Start backing databases + FastAPI API (:8000)
docker compose -f docker/docker-compose.yml up --build

# Or start infrastructure databases only while developing locally
docker compose -f docker/docker-compose.yml up -d neo4j postgres redis
```

| Service | Container | Image / Build | Exposed Ports | Healthcheck |
| :--- | :--- | :--- | :--- | :--- |
| `neo4j` | `bharatcontract_neo4j` | `neo4j:5.18.0` (+ APOC) | `7474` (HTTP), `7687` (Bolt) | `cypher-shell 'RETURN 1'` |
| `postgres` | `bharatcontract_postgres` | `postgres:16` | `5432` | `pg_isready` |
| `redis` | `bharatcontract_redis` | `redis:7-alpine` | `6379` | `redis-cli ping` |
| `api` | `bharatcontract_api` | `docker/Dockerfile` (`uvicorn app.main:app`) | `8000` | `curl -fsS http://localhost:8000/healthz` |

Start the Next.js frontend separately in dev (`npm --prefix frontend run dev`) or production (`npm --prefix frontend run build && npm --prefix frontend run start`) pointing `BACKEND_URL` at `:8000`.

### Docker & Packaging Caveats
- **`.dockerignore` Excludes `data/processed/`:** Containerized builds degrade cleanly without the CUAD keyword bank unless mounted at runtime; the bundled `models/*.7z` archives are included.
- **Exposure:** Default compose env sets `AUTH_ENABLED=false` and `API_HOST=0.0.0.0`. Enable `AUTH_ENABLED=true` and set a strong random `AUTH_SECRET_KEY` before exposing ports externally.
- **Root Duplicate Packages (`tests/test_no_stale_duplicates.py`):** Top-level duplicate copies exist alongside `nlp/*` solely for flat Docker `PYTHONPATH=/app` compatibility; always edit modules under `nlp/*`, never root duplicates directly without syncing.

---

## Graceful Degradation Matrix

| Missing Dependency | System Behaviour |
| :--- | :--- |
| **PostgreSQL down / unconfigured** | `postgres_available()` caches outage cooldown (`30s`); jobs and contract summaries remain queryable in-process via the `MAX_IN_MEMORY_JOBS=200` mirror |
| **Neo4j down / unconfigured** | Graph writes log a warning; `GET /api/v1/graph/{contract_id}` seamlessly synthesizes `Contract`/`Clause`/`Obligation`/`Risk` nodes & edges from the analyzed `JobInfo` result |
| **PyTorch / Transformers not installed (`[ml]`)** | `classifier_ml.py` and `ner_ml.py` return `None` / pass through cleanly; rule-based classifier + bundled TF-IDF (`py7zr`) + OpenNyAI offline regex NER remain active |
| **Tesseract / `pdfplumber` failures** | Falls back through `PyMuPDF` text extraction; fails cleanly with structured `DocumentParseError` if minimum text quality thresholds (`200` chars) cannot be met |
| **`data/processed/` absent** | Rule classifier continues with curated built-in rules (CUAD keyword bank omitted transparently); `BCC_EVAL_MODE=ci` forces missing evaluation corpora to fail instead of skipping |

---

## Testing & Continuous Integration

### Python Test Suites & Linting
```bash
# Core NLP, API, provenance, and ContractNLI/LegalBench/OpenNyAI suites
uv run --no-project python -m pytest \
  tests/test_samples_api.py tests/test_legal_nlp_benchmarks.py \
  tests/test_indian_contracts.py tests/test_evaluation_harness.py \
  tests/test_gold_annotations_valid.py tests/test_evidence_binding.py \
  tests/test_negation_and_context.py tests/test_risk_rules.py \
  tests/test_risk_quality.py tests/test_classifier_accuracy.py \
  tests/test_api_smoke.py tests/test_pipeline_hardening.py -q

# Fail strictly on missing evaluation corpora
BCC_EVAL_MODE=ci uv run --no-project python -m pytest tests/test_provenance.py -q

# Lint (matches pyproject.toml target py310 rules E, F, I, W, B)
uv run --no-project python -m ruff check nlp app tests
```

### Frontend Typecheck, Lint, Unit & E2E Tests
```bash
npm --prefix frontend run typecheck    # TypeScript tsc --noEmit
npm --prefix frontend run lint         # ESLint (next lint)
npm --prefix frontend test             # Vitest unit suite (set RUN_REAL_BACKEND=1 for live probes)
npm --prefix frontend run build        # Production Next.js build verification
RUN_E2E_BACKEND=1 npm --prefix frontend run e2e   # Playwright end-to-end test against :8000 + :3000
```

GitHub Actions (`.github/workflows/ci.yml`) runs both **`lint-and-test`** (Python 3.10–3.12 Matrix: Ruff, `verify_provenance.py`, targeted Pytest) and **`frontend`** (`npm ci`, `typecheck`, `lint`, `test`, `build`).

---

## Repository Structure

```text
app/                            FastAPI application package
  api/                          routes_auth.py, routes_contracts.py, routes_graph.py, routes_jobs.py, deps.py
  core/                         config.py (Settings), logging.py, security.py, exceptions.py, time.py
  db/                           neo4j.py, postgres.py, queries.py
  models/                       schemas.py (Pydantic contracts, clauses, NLI, samples, graphs, auth)
  services/                     analyzer.py, parser.py, segmenter.py, jobs.py, samples.py
  utils/                        text.py, fs.py
nlp/                            Domain NLP & risk intelligence modules
  clause_classification/        classifier.py, tfidf_model.py, classifier_ml.py (InLegalBERT adapter)
  context/                      resolver.py (cross-references, definitions, precedence)
  datasets/                     cuad.py, maud.py, contract_nli.py, legalbench.py, unified.py, manifest.py, splits.py, coverage.py
  evaluation/                   benchmarks.py, cases.py, harness.py, metrics.py, classifier_metrics.py, family_split.py
  ner/                          ner.py, indian_legal_ner.py (OpenNyAI STATUTE/PROVISION/COURT/PRECEDENT), ner_ml.py
  nli/                          contract_nli.py (17-hypothesis NDA verification engine)
  obligation_extraction/        extractor.py
  risk_scoring/                 rules.py, case_law.py, scorer.py, risk_model.py
  provenance.py                 Runtime lineage verifier & token emitter
  taxonomy.py                   Single canonical 26-label source of truth + dataset maps
frontend/                       Next.js 14 ("Redline") App Router frontend
  src/app/                      /, /upload, /corpus, /contracts, /obligations, /graph, /compare, /jobs/[id], /contracts/[id]/*
  src/components/               Editorial layout, DropZone, ClauseDocument, FindingDetail, Obligations, Graph, Badges
  src/features/                 React Query hooks, review highlighters, comparison diff logic, risk grouping, auth
  src/lib/                      API client, server-fetch, severity, formatting, constants
  src/types/                    Auto-generated OpenAPI TS definitions (api.ts + index.ts)
  tests/ & e2e/                 Vitest + Playwright test suites
data/
  raw/                          Bundled realistic sample contracts
  datasets/                     CUAD / MAUD source corpora
  fake_contracts/               240 generated synthetic Indian contracts + contracts_index.json
  processed/                    Generated train-only corpora + SHA-256 manifests (ignored in Docker/git as configured)
models/                         Bundled .7z classifier archives + PROVENANCE_STATUS.json + HF cache
scripts/                        Demo, generator, provenance, benchmark, and training CLIs
tests/                          Unit, integration, security, provenance, and benchmark regression suites
docker/                         Dockerfile & docker-compose.yml (Neo4j, PostgreSQL, Redis, FastAPI)
reports/evaluations/            Reproducible synthetic & multi-benchmark evaluation reports
```

---

## Disclaimer & Governance

**BharatContract AI provides automated contract analysis strictly for informational purposes only and does not constitute legal advice.** Statutory and case-law references surfaced by the engine are unverified educational pointers (`verified_on: null`) and risk scores are rule-based prioritization heuristics — never legal conclusions or compliance certifications. All findings should be reviewed by a qualified Indian advocate or legal counsel before executing or relying upon any commercial agreement.

See [plan.md](plan.md) and [AGENTS.md](AGENTS.md) for architectural governance and coding conventions.
