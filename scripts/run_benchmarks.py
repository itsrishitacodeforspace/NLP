"""Run ContractNLI, LegalBench, and OpenNyAI NER benchmarks and write reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from nlp.evaluation.benchmarks import run_all_benchmarks

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "evaluations"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run BharatContract AI benchmark suite")
    parser.add_argument("--contract-nli", type=Path, default=None, help="Path to ContractNLI JSON split")
    parser.add_argument("--legalbench", type=Path, default=None, help="Path to LegalBench task directory")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()

    results = run_all_benchmarks(
        contract_nli_path=args.contract_nli,
        legalbench_dir=args.legalbench,
    )
    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.out_dir / "benchmarks_report.json"
    md_path = args.out_dir / "benchmarks_report.md"

    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    cnli = results["contract_nli"]
    lb = results["legalbench"]
    ner = results["opennyai_ner"]
    md_lines = [
        "# Multi-Benchmark Evaluation Report",
        "",
        f"> {results['disclaimer']}",
        "",
        "## 1. ContractNLI (Document-Level NDA Inference & Evidence Grounding)",
        f"- Origin: `{cnli['dataset_origin']}`",
        f"- Documents / Pairs: {cnli['documents']} / {cnli['pairs_evaluated']}",
        f"- Accuracy: {cnli['accuracy']:.1%}",
        f"- Macro F1: {cnli['macro_f1']:.4f}",
        f"- Mean Evidence IoU: {cnli['mean_evidence_iou']:.4f}",
        f"- Evidence Offset Integrity: {'OK' if cnli['evidence_offset_integrity'] else 'FAILED'}",
        "",
        "## 2. LegalBench Contract Suite (`unfair_tos`, `cuad_*`, `contract_nli_*`, `contract_qa`)",
        f"- Origin: `{lb['dataset_origin']}`",
        f"- Examples Evaluated: {lb['examples_evaluated']} ({lb['passed']} passed)",
        f"- Accuracy: {lb['accuracy']:.1%}",
        "",
        "## 3. OpenNyAI-Aligned Indian Legal NER (`STATUTE`, `PROVISION`, `COURT`, `PRECEDENT`)",
        f"- Origin: `{ner['dataset_origin']}`",
        f"- Precision / Recall / F1: {ner['precision']:.4f} / {ner['recall']:.4f} / {ner['f1']:.4f}",
        f"- Provision-to-Statute Links: {ner['provision_statute_links']}",
        f"- Character Offset Integrity: {'OK' if ner['offset_integrity'] else 'FAILED'}",
    ]
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(
        f"ContractNLI({cnli['dataset_origin']}): acc={cnli['accuracy']:.1%} macro_f1={cnli['macro_f1']:.3f} | "
        f"LegalBench({lb['dataset_origin']}): acc={lb['accuracy']:.1%} | "
        f"OpenNyAI_NER: f1={ner['f1']:.3f}"
    )
    print(f"Wrote {md_path} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
