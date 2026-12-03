# BharatContract AI - SEE evaluation results

- Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c` - experiment date: 2026-12-03 (runs 12:27-12:46 IST)
- Machine: AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0
- Config: repo defaults via env override ENABLE_ML_ENCODER=false (local .env sets true; overridden per command), ENABLE_OCR_FALLBACK=true unless stated
- Raw outputs: `experiments/results/raw/`; charts: `experiments/results/charts/`
- Scope honesty: numbers below are measured on this machine on synthetic/locally-authored clauses. They are NOT real-world or Indian-law accuracy (no Indian gold corpus exists).

## E1 - Baseline and reproducibility

Command(s): see rows. Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`.

| check | command | result | source |
|---|---|---|---|
| test suite | `uv run --no-project python -m pytest -q --tb=no --junitxml=experiments/results/raw/junit.xml` | total=573 passed=548 failed=12 errors=2 skipped=11 | SYNTHETIC |
| CLI demo | `uv run --no-project python scripts/run_demo.py` | EXIT=0; clauses=12 obligations=13 risk_score=100.0 | SYNTHETIC |
| synthetic evaluation | `uv run --no-project python scripts/run_evaluation.py` | cases=17 passing=16 regressions=1 (complete_contract) invariants=OK/OK/OK=OK | SYNTHETIC |
| provenance gate | `uv run --no-project python scripts/verify_provenance.py` | EXIT=1; 5 failures (data/processed artifacts missing) | SYNTHETIC |

Top risks (demo): Automatic renewal (medium); Broad indemnification (high); Uncapped liability (critical); Very tight breach-notification window (medium); Arbitration seat vs. venue mismatch (high)

Failing/erroring tests (14): `tests.test_evaluation_harness::test_no_unexpected_regressions`, `tests.test_evaluation_harness::test_known_limitations_match_declared`, `tests.test_legal_nlp_benchmarks::test_config_defaults_use_indian_legal_backbones`, `tests.test_legal_nlp_benchmarks::test_ml_adapters_degrade_gracefully_when_disabled`, `tests.test_no_stale_duplicates::test_root_duplicates_are_identical_or_shimmed`, `tests.test_no_stale_duplicates::test_duplicate_inventory_is_complete`, `tests.test_pipeline_hardening::test_ocr_unavailable_warns_on_low_text_pages`, `tests.test_realistic_fixtures::test_scanned_pdf_graceful_failure`, `tests.test_realistic_fixtures::test_large_txt_truncation_path`, `tests.test_regression_detector.TestRegressionDetector::test_cli_normal_clean_comparison_exits_0`, `tests.test_risk_model::test_weak_label_uses_rules_and_type_priors`, `tests.test_rules_vs_hybrid::test_script_runs_on_20_rows_and_writes_required_keys`, `tests.test_rules_vs_hybrid::test_honesty_banner_present_in_outputs`, `tests.test_zz_probe::test_probe`

Notes:
- 5 of the failures match the brief's expected environment issues: 2 Tesseract-present failures (`test_ocr_unavailable_warns_on_low_text_pages`, `test_scanned_pdf_graceful_failure`), 2 `test_rules_vs_hybrid` errors (missing `data/processed/clause_classifier.csv`), 1 `test_zz_probe` hard-coded path.
- 2 failures are attributable to the local `.env` (ENABLE_ML_ENCODER=true) changing settings defaults: `test_config_defaults_use_indian_legal_backbones`, `test_ml_adapters_degrade_gracefully_when_disabled`.
- `complete_contract` evaluation regression: RISK_LIABILITY_002 fired as a false positive where the case expects absence (observed rules: ML_RISK_001, RISK_DISPUTE_001, RISK_LIABILITY_002, RISK_STAMP_001, RISK_TDS_001). Recorded, not fixed.
- Remaining findings recorded as-is: root-duplicate drift (`test_no_stale_duplicates` x2), 2,000,000-char truncation off-by-18142 (`test_large_txt_truncation_path`), Windows console `UnicodeEncodeError` on U+2705 (`test_regression_detector`), `weak_label` returning 'high' (`test_risk_model`).

## E2 - Ground-truth agreement on 240 synthetic contracts [CHART]

Command: `uv run --no-project python experiments/scripts/run_corpus_pass.py --out experiments/results/raw/e2e5_pass_on.jsonl` + `experiments/scripts/e2_metrics.py` (method: rule_id presence in analyse_path risks vs index ground truth).
Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`. Source label: SYNTHETIC. n=240 (data/fake_contracts/contracts_index.json).

| Rule | Ground truth field | n | TP | FP | FN | TN | Precision | Recall | F1 | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| RISK_LIABILITY_001 | has_uncapped_liability | 240 | 0 | 0 | 88 | 152 | 0.000 | 0.000 | 0.000 | SYNTHETIC |
| RISK_RENEWAL_001 | auto_renew | 240 | 95 | 0 | 0 | 145 | 1.000 | 1.000 | 1.000 | SYNTHETIC |
| RISK_ARB_001 | arbitration_seat in {Singapore, London} | 240 | 87 | 0 | 18 | 135 | 1.000 | 0.829 | 0.906 | SYNTHETIC |
| RISK_GOV_001 | governing_law not containing 'India' | 240 | 0 | 0 | 36 | 204 | 0.000 | 0.000 | 0.000 | SYNTHETIC |

Recall by category (n = contracts in category; n_gt_pos = ground-truth positives in category; recall undefined (n_gt_pos=0) shown as -):

| Rule | Consulting | Employment | Lease | MSA | NDA | SPA | Service | Vendor |
|---|---|---|---|---|---|---|---|---|
| RISK_LIABILITY_001 | 0.000 (n=30, gt+=13) | 0.000 (n=30, gt+=8) | 0.000 (n=30, gt+=8) | 0.000 (n=30, gt+=9) | 0.000 (n=30, gt+=11) | 0.000 (n=30, gt+=16) | 0.000 (n=30, gt+=10) | 0.000 (n=30, gt+=13) |
| RISK_RENEWAL_001 | 1.000 (n=30, gt+=14) | 1.000 (n=30, gt+=11) | 1.000 (n=30, gt+=16) | 1.000 (n=30, gt+=11) | 1.000 (n=30, gt+=9) | 1.000 (n=30, gt+=12) | 1.000 (n=30, gt+=11) | 1.000 (n=30, gt+=11) |
| RISK_ARB_001 | 0.867 (n=30, gt+=15) | 0.800 (n=30, gt+=10) | 0.889 (n=30, gt+=18) | 0.714 (n=30, gt+=14) | 0.923 (n=30, gt+=13) | 0.733 (n=30, gt+=15) | 0.778 (n=30, gt+=9) | 0.909 (n=30, gt+=11) |
| RISK_GOV_001 | 0.000 (n=30, gt+=6) | 0.000 (n=30, gt+=1) | 0.000 (n=30, gt+=9) | 0.000 (n=30, gt+=1) | 0.000 (n=30, gt+=3) | 0.000 (n=30, gt+=5) | 0.000 (n=30, gt+=7) | 0.000 (n=30, gt+=4) |

Notes:
- CONFIRMS the brief's expected result: RISK_LIABILITY_001 recall 0.000 - it missed all 88 has_uncapped_liability=true contracts (fixed 6-phrase trigger list).
- RISK_GOV_001 never fired on the corpus at all (0 TP against 36 foreign-law contracts).
- RISK_RENEWAL_001 is perfect on this corpus; RISK_ARB_001 misses 18 foreign-seat contracts.
- Charts: charts/e2_agreement.png, charts/e2_recall_by_category.png. This is agreement with synthetic generator metadata - NOT real-world accuracy.

## E3 - Wording robustness of the uncapped-liability rule [CHART]

Command: `uv run --no-project python experiments/scripts/e3_robustness.py` (20 variant + 20 control clauses in experiments/case_template.txt, run via analyse_bytes). Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`.

| Clause style | n | Rule fired | Recall | Source |
|---|---|---|---|---|
| Variant wording (meaning identical, no trigger phrase) | 20 | 0 | 0.000 | LOCAL |
| Control (rule's own trigger phrases) | 20 | 20 | 1.000 | LOCAL |

Notes:
- Variants were programmatically asserted to contain none of the 6 trigger substrings from `nlp/risk_scoring/rules.py::rule_uncapped_liability` (unlimited liability / without limitation of liability / no limitation on liability / shall be liable for all damages / liable for any and all damages / fully liable).
- The rule fired on every control phrase and on zero variant wordings: wording coverage, not logic, is the gap.
- Chart: charts/e3_robustness.png. LOCAL result - hand-written clauses, n=20 per set.

## E4 - Hybrid vs rules-only clause classification

Command: `uv run --no-project python scripts/eval_rules_vs_hybrid.py --out-json ... --out-md ...`. Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`.

| Model | Acc@1 | Acc@3 | macro-F1 | Source |
|---|---|---|---|---|
| rules-only | not run | not run | not run | - |
| hybrid | not run | not run | not run | - |

Exact error (exit 1): `FileNotFoundError: [Errno 2] No such file or directory: 'data\\processed\\clause_classifier.csv'` - `data/processed/clause_classifier.csv` is missing (same root cause as the E1 provenance gate failures and the 2 test errors). The held-out family-disjoint comparison (`scripts/eval_heldout.py`) depends on the same missing files and was therefore also not run.
- Prior recorded numbers in the repo journal (0.337/0.916 Acc@1, TRAIN-corpus, banner-labelled) are NOT re-reported as results here - they were not reproduced in this session.

## E5 - Speed and scaling [CHART]

Command: same corpus pass as E2 (`run_corpus_pass.py --booster on`), timed with `time.perf_counter()` per `analyse_path` call; idle machine (dev servers stopped). Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`. Source label: SYNTHETIC. n=240.

| Metric | Value (seconds per contract) | Machine |
|---|---|---|
| mean | 0.1228 | AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0 |
| median | 0.0980 | AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0 |
| p95 | 0.1067 | AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0 |
| max (first contract, includes model load) | 5.7914 | AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0 |
| min | 0.0941 | AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0 |
| total wall-clock for 240 contracts | 29.90 (sum of per-contract 29.48) | AMD Ryzen 9 8940HX, 15.2 GB RAM, Windows 11 Home, Python 3.12.14, uv 0.12.5, tesseract 5.4.0 |

Notes:
- Per-contract time is essentially flat vs contract size in this corpus (all small text contracts); the max is the first call, which includes lazy model loading. Chart: charts/e5_speed.png (scatter, time vs characters).
- These are single-run in-process timings on synthetic text contracts - not a load test and not a benchmark.

## E6 - Ablation of the ML booster [CHART]

Command: two corpus passes (`run_corpus_pass.py --booster on|off`; off = `_augment_with_ml_risks` replaced with identity before pipeline use, per brief). Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`. Source label: SYNTHETIC. n=240.

| Setting | Total findings | ML findings | Contracts with a changed risk id set |
|---|---|---|---|
| Booster ON | 2092 | 1400 | 240 |
| Booster OFF | 692 | 0 | - |

Notes:
- The booster is purely additive here: OFF loses exactly the 1400 ML_RISK_001 findings and nothing else (every changed set contains only ML_RISK_001 ids added). All 240 contracts receive at least one ML finding - the booster fires on literally every contract in this corpus, which is worth a slide caveat.
- No accuracy computed for ML findings - there is no ground truth for them (per brief).
- Chart: charts/e6_ablation.png.

## E7 - OCR fallback check [CHART]

Command: `experiments/scripts/e7_ocr.py --phase build` then `--phase analyse --ocr on|off` with ENABLE_OCR_FALLBACK=true/false. Date: 2026-12-03. Commit: `4e03e16a73e815f26386df0f937b1c01fe490c1c`. Source label: LOCAL (3 plain-text contracts from data/fake_contracts/nda/, converted to image-only PDFs).

| File | CER | Analysis produced clauses (yes/no) | Source |
|---|---|---|---|
| nda_contract_01.txt | 0.013 | yes (OCR on: 23 clauses); no (OCR off: DocumentParseError) | LOCAL |
| nda_contract_02.txt | 0.012 | yes (OCR on: 23 clauses); no (OCR off: DocumentParseError) | LOCAL |
| nda_contract_03.txt | 0.014 | yes (OCR on: 24 clauses); no (OCR off: DocumentParseError) | LOCAL |

Notes:
- DEVIATION (recorded per brief rule 6): LibreOffice (`soffice`) is NOT installed on this machine, so the intermediate text PDF was generated with PyMuPDF instead of `soffice --convert-to pdf`; rasterisation to PNG and image-only PDF assembly are PyMuPDF as specified.
- CER = levenshtein(OCR text, source text) / len(source), computed on pytesseract output of the 200-DPI rasters. Whitespace-normalised secondary values: nda_contract_01.txt=0.003, nda_contract_02.txt=0.002, nda_contract_03.txt=0.005.
- n=3 files is a small sample - say so on the slide. With OCR enabled the full pipeline recovered 23/23/24 clauses per file; with OCR disabled all 3 fail cleanly with DocumentParseError (graceful degradation).
- Chart: charts/e7_ocr_cer.png.

## E8 - Hand-labelled real contracts

Not run: the brief requires user-provided labels for 10 real contracts (uncapped liability / auto-renewal / foreign governing law). No labels were provided. Per the brief, no significance claims would be made at n<30 in any case.
