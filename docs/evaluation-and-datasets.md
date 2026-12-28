# Datasets, Provenance, Evaluation & Rule Catalog

This document separates three things that are often conflated in legal NLP projects:

1. **Artifact provenance (data lineage):** Checks where training bytes came from and whether train/test splits stayed separated. Does **not** measure accuracy.
2. **Software-behaviour checks:** Deterministic synthetic tests confirming that rules, evidence offsets, and negation windows behave as designed.
3. **Held-out evaluation:** Empirical classification scores on family-disjoint US CUAD test documents. Does **not** establish Indian-law validity.

---

## Public Research Corpora (`nlp/datasets/`)

| Dataset | Module | Integration Scope |
| :--- | :--- | :--- |
| **CUAD v1** *(Contract Understanding Atticus Dataset)* | `nlp/datasets/cuad.py` | 41 categories mapped to `INTERNAL_LABELS`; train-split extraction into `data/processed/cuad_examples.jsonl` (`22,450` rows) & `cuad_keyword_bank.json` |
| **MAUD** *(Merger Agreement Understanding Dataset)* | `nlp/datasets/maud.py` | 22 `text_type` classes + question hints mapped to `INTERNAL_LABELS`; train/dev extraction into `maud_examples.jsonl` (`32,580` rows) |
| **Stanford ContractNLI** | `nlp/datasets/contract_nli.py`, `nlp/nli/contract_nli.py` | Loader for upstream `stanfordnlp/contract-nli` JSON schema + runtime 17-hypothesis evidence-bound NDA engine |
| **HazyResearch LegalBench** | `nlp/datasets/legalbench.py` | Loader for `cuad_*`, `contract_nli_*`, `maud_*`, `contract_qa`, and `unfair_tos` TSV splits + `RISK_UNFAIR_MOD_001` rule |
| **OpenNyAI / InLegalBERT** | `nlp/ner/indian_legal_ner.py`, `classifier_ml.py` | 4 offline Indian legal NER classes (`STATUTE`, `PROVISION`, `COURT`, `PRECEDENT`), opt-in `en_legal_ner_trf`, and `law-ai/InLegalBERT` backbone |

---

## Synthetic Indian Commercial Corpus (`240` Contracts)

Generated reproducibly via `scripts/generate_fake_contracts.py` into `data/fake_contracts/<category>/` with metadata indexed in `data/fake_contracts/contracts_index.json` (served live at `/corpus` and `/api/v1/contracts/samples`):

- **`MSA`** (Master Services Agreements) — `30`
- **`NDA`** (Mutual Non-Disclosure Agreements) — `30`
- **`Employment`** (Executive & Staff Agreements, testing §27 ICA non-competes) — `30`
- **`Vendor`** (Procurement & Supply Chain Agreements, GST/TDS/SLA) — `30`
- **`Lease`** (Commercial Office & Facility Leases, stamp duty & lock-in) — `30`
- **`Service`** (SaaS & Managed Cloud Agreements, DPDP Act 2023) — `30`
- **`SPA`** (Share Purchase Agreements, reps/warranties & closing conditions) — `30`
- **`Consulting`** (Strategic Advisory Agreements, IP & termination) — `30`

All parties, CINs, GSTINs, and agreements in `data/fake_contracts/` and `data/raw/` are fictional/synthetic.

---

## Artifact Provenance (`nlp/provenance.py`, `scripts/verify_provenance.py`)

Generated datasets under `data/processed/` ship alongside `<artifact>.manifest.json` pinned by SHA-256 hash and split identity (`nlp/datasets/splits.py`).

- **Source authentication basis:** `internal-partition-consistency` (`upstream_authenticated: false` in `models/PROVENANCE_STATUS.json`). Hashes were computed locally from the checkout — no upstream CUAD checksum was consulted.
- **Bundled classifier archives (`models/tfidf_classifier.7z`, `models/risk_classifier.7z`):** Status is `train-only-verified` (retrained 2026-11-03 from manifest-verified `split=train` rows of `data/processed/clause_classifier.csv`, `9,278` rows across 408 CUAD train docs, covering 14 of 26 canonical labels). Runtime logs and `/healthz` still emit `PROVENANCE_UNVERIFIED[...;status=train-only-verified]` so lineage caveats remain visible.

Verify locally:

```bash
uv run python scripts/verify_provenance.py
```

---

## Recorded Evaluation Results (`reports/evaluations/`)

### 1. Family-Disjoint Held-Out CUAD Clause Classification

Source: [heldout_family_disjoint_20261103.md](../reports/evaluations/heldout_family_disjoint_20261103.md)

Evaluated on **95 CUAD test documents** (`5,039` annotated examples) that are family-disjoint from train (7 near-duplicate test documents excluded by normalised title + 8-gram character-shingle overlap >= 0.5). US contracts only; measures in-dataset CUAD generalization, not Indian-law performance.

| Mode | Acc@1 | Acc@3 | Macro-F1@1 | Weighted-F1@1 | Macro-F1@3 | Weighted-F1@3 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `rule-only` | `0.1840` | `0.2526` | `0.1314` | `0.1978` | `0.1373` | `0.2164` |
| `hybrid` (rules + TF-IDF) | `0.4009` | `0.5324` | `0.4034` | `0.4133` | `0.2046` | `0.3680` |

### 2. ML Risk-Booster Delta (In-Distribution Training Corpus Check)

Source: [risk_booster_delta_20261103.md](../reports/evaluations/risk_booster_delta_20261103.md)

Run twice on a deterministic CUAD train sample (`n=300` docs, seed `20261103`): booster off vs booster on. **Not** a generalization estimate.

- Rule findings (off / on): `1,531` / `1,531`
- `ML_RISK_001` findings added: `63` (`0` redundant on already rule-flagged clauses)
- Clauses with changed score/level: `63 / 580`
- Documents with changed overall score/level: `60 / 300`

### 3. Synthetic Pipeline Behaviour Suite

Source: [synthetic_eval_results.md](../reports/evaluations/synthetic_eval_results.md)

- **`17 / 17` synthetic edge cases passing** (`0` known limitations failing, `0` regressions) covering uncapped liability, auto-renewal calibration, passive-voice obligations, cross-reference cap resolution (`Clause 7.4`), negated stamp/TDS phrases, and evidence-integrity invariants (`model_findings_are_unverified`, `clause_rule_findings_have_direct_span`, `contract_level_findings_are_scoped_unverified`).
- This is a deterministic software-behaviour check, **not** a measure of legal accuracy.

### 4. Multi-Benchmark Sanity Checks (`local-synthetic`)

Source: [benchmarks_report.md](../reports/evaluations/benchmarks_report.md)

Running `scripts/run_benchmarks.py` without external dataset paths executes deterministic internal `local-synthetic` fixtures (`ContractNLI`: 2 docs / 18 pairs, `100.0%` acc; `LegalBench`: `8/8`; `OpenNyAI_NER`: `1.0000` P/R/F1, `3/3` provision-statute links). Supply `--contract-nli` and `--legalbench` pointing at upstream datasets for real external measurement.

---

## Risk Rule Catalog

Defined in `nlp/risk_scoring/rules.py` and `nlp/risk_scoring/risk_model.py`. All curated citations in `nlp/risk_scoring/case_law.py` carry `verified_on: null`.

| Rule ID | Name | Typical Severity | Trigger Summary | Curated Authority (`case_law.py`) |
| :--- | :--- | :--- | :--- | :--- |
| `RISK_LIABILITY_001` | Uncapped liability | Critical | Explicit unlimited / uncapped liability | *Brojo Nath Ganguly*, (1986) 3 SCC 156; *ONGC v. Saw Pipes*, (2003) 5 SCC 705 |
| `RISK_LIABILITY_002` | Missing liability cap | High | Liability clause exposes party without explicit monetary cap | *ONGC Ltd. v. Saw Pipes Ltd.*, (2003) 5 SCC 705 (ICA s. 74) |
| `RISK_CONFLICT_001` | Contradictory liability caps | High | Cross-clause conflict (cap in one clause vs unlimited in another) | Cross-clause contradiction detector |
| `RISK_TERM_001` | One-sided termination for convenience | High | Unilateral convenience termination without mutual notice/cure | Indian Contract Act, 1872, ss. 10, 23 & 27 |
| `RISK_RENEWAL_001` | Automatic renewal | High / Medium | Evergreen renewal (calibrated to Medium when adequate notice present) | Commercial lock-in review prompt |
| `RISK_INDEMNITY_001` | Broad indemnification | High | Indemnifies "any and all claims from any cause whatsoever" | *Gajanan Moreshwar*, AIR 1942 Bom 302 |
| `RISK_ARB_001` | Arbitration seat/venue mismatch | High | Foreign seat (e.g., Singapore/London) with domestic venue/law | *BALCO*, (2012) 9 SCC 552; *BGS SGS Soma*, (2020) 4 SCC 234; Arb. Act ss. 2(2), 20 |
| `RISK_GOV_001` | Foreign governing law in domestic contract | High | Foreign law selected for an Indian-jurisdiction agreement | Indian Contract Act, 1872, s. 28 |
| `RISK_UNFAIR_MOD_001` | Unilateral modification without notice | High | LegalBench `unfair_tos`-aligned unilateral amendment trigger | ICA s. 10 & Consumer Protection Act, 2019 s. 2(46) |
| `RISK_DATA_MISSING` | Missing data protection clause | High | Personal data referenced without DP/breach allocation | Digital Personal Data Protection Act, 2023, s. 8(6) & s. 33 |
| `MISSING_CLAUSE_*` | Missing mandatory clauses | High | Contract lacks `Governing Law`, `Termination`, or `Limitation of Liability` | Document-wide phrase & annexure search (`unverified`) |
| `RISK_DATA_001` | Tight breach-notification window | Medium | ≤ 24h personal-data / security breach notification SLA | Digital Personal Data Protection Act, 2023, s. 8(6) |
| `RISK_STAMP_001` | Stamp duty language not detected | Medium | Prompt to confirm stamp duty / e-stamp / franking (once per contract) | Indian Stamp Act, 1899 ss. 33, 35; *Hindustan Steel*, (1969) 1 SCC 597 |
| `RISK_S124_001` | Indemnity may not cover direct losses | Medium | Indemnity lacks explicit direct/first-party loss coverage | Indian Contract Act ss. 124–125; *Gajanan Moreshwar*, AIR 1942 Bom 302 |
| `RISK_NONCOMPETE_001` | Post-employment non-compete | Medium | Restrictive post-termination covenant under ICA s. 27 | Indian Contract Act, 1872, s. 27 |
| `RISK_NDA_001` | NDA missing confidentiality carve-outs | Medium | NDA lacks public-domain or independent-development exceptions | ICA s. 27 & Confidentiality Principles |
| `RISK_DISPUTE_001` | Silent on dispute resolution | Medium | No arbitration or exclusive court forum clause found | Arbitration & Conciliation Act, 1996 / CPC 1908 ss. 5–6 |
| `RISK_TDS_001` | TDS language not detected | Low | Service/vendor payment agreement without s. 194C/J wording | Income Tax Act, 1961, ss. 194C / 194J, 201 & 40(a)(ia) |
| `ML_RISK_001` | Weakly-supervised ML recall booster | Up to Medium | Bundled `models/risk_classifier.7z` runs only on unflagged clauses (`source="model"`, `unverified`) | Recall booster — no standalone authority |

---

## ContractNLI 17 Hypotheses

Defined in `nlp/nli/contract_nli.py` and mapped to `INTERNAL_LABELS` in `nlp/taxonomy.py`:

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
