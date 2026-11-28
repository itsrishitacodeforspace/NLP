# Multi-Benchmark Evaluation Report

> Entries marked dataset_origin='local-synthetic' are deterministic internal sanity checks, not external generalization estimates. Supply upstream Stanford ContractNLI JSON and HazyResearch LegalBench TSVs for full external benchmark measurement.

## 1. ContractNLI (Document-Level NDA Inference & Evidence Grounding)
- Origin: `local-synthetic`
- Documents / Pairs: 2 / 18
- Accuracy: 100.0%
- Macro F1: 1.0000
- Mean Evidence IoU: 1.0000
- Evidence Offset Integrity: OK

## 2. LegalBench Contract Suite (`unfair_tos`, `cuad_*`, `contract_nli_*`, `contract_qa`)
- Origin: `local-synthetic`
- Examples Evaluated: 8 (8 passed)
- Accuracy: 100.0%

## 3. OpenNyAI-Aligned Indian Legal NER (`STATUTE`, `PROVISION`, `COURT`, `PRECEDENT`)
- Origin: `local-synthetic`
- Precision / Recall / F1: 1.0000 / 1.0000 / 1.0000
- Provision-to-Statute Links: 3/3
- Character Offset Integrity: OK
