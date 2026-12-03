# SUMMARY - numbers for the SEE slides

- Scope: all numbers measured on commit 4e03e16a73e815f26386df0f937b1c01fe490c1c, 2026-12-03, AMD Ryzen 9 8940HX; synthetic/LOCAL data only - do NOT present as real-world or Indian-law accuracy.
- Test suite: 548/573 passed, 12 failed, 2 errors, 11 skipped (5 failures are the brief's expected environment issues; 1 real regression: `complete_contract` false-positive RISK_LIABILITY_002; 2 caused by the local .env ML flag).
- Synthetic 240-contract agreement: RISK_RENEWAL_001 P/R/F1 = 1.000/1.000/1.000; RISK_ARB_001 = 1.000/0.829/0.906; RISK_LIABILITY_001 = 0.000/0.000/0.000 (misses all 88 uncapped contracts); RISK_GOV_001 = 0.000/0.000/0.000 (never fires).
- Wording robustness (LOCAL): uncapped-liability rule recall 0.000 on 20 alternative wordings vs 1.000 on 20 controls using its own trigger phrases - the trigger list is the bottleneck.
- Speed (synthetic, in-process): mean 0.1228s, median 0.0980s, p95 0.1067s per contract; 240 contracts in 29.9s wall on one machine.
- ML booster ablation: ON adds 1400 ML_RISK_001 findings to 240/240 contracts (2092 vs 692 total); purely additive, no accuracy claim (no ground truth).
- OCR (LOCAL, n=3): CER 0.012-0.014 on image-only PDFs; analysis produces 23-24 clauses/file with OCR on and fails cleanly (DocumentParseError) with OCR off.
- Not run: E4 classifier comparison and held-out eval (need missing data/processed/clause_classifier.csv - exact FileNotFoundError recorded); E8 needs user labels.
- Chart files: e2_agreement.png, e2_recall_by_category.png, e3_robustness.png, e5_speed.png, e6_ablation.png, e7_ocr_cer.png.
- Slide caveat: the 0-100 risk score is a prioritisation heuristic, not a probability; case-law pointers are unverified.