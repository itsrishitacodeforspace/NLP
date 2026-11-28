"""Multi-benchmark evaluator for ContractNLI, LegalBench, and OpenNyAI NER.

Honesty rule: whenever upstream dataset files (``data/datasets/contract_nli/``,
``data/datasets/legalbench/``) are absent, the evaluator runs against the
explicitly labelled local sanity suites and records ``dataset_origin="local-synthetic"``
so internal sanity checks are never conflated with external benchmark scores.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.models.schemas import Clause, ContractSummary, ContractType
from nlp.clause_classification.classifier import classify_clause
from nlp.datasets.contract_nli import (
    ContractNLIDocument,
    local_nda_benchmark_suite,
)
from nlp.datasets.contract_nli import (
    load_documents as load_contract_nli_docs,
)
from nlp.datasets.legalbench import (
    LegalBenchRow,
    load_tsv_task,
    local_legalbench_benchmark_suite,
)
from nlp.evaluation.metrics import compute_classification_metrics, span_iou
from nlp.ner.indian_legal_ner import extract_indian_legal_entities, normalize_legal_provisions
from nlp.nli.contract_nli import NLI_LABELS, evaluate_hypothesis_on_text
from nlp.risk_scoring.rules import apply_rules

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class LegalNERGoldCase:
    """One labeled passage for OpenNyAI-aligned Indian legal NER evaluation."""

    case_id: str
    text: str
    expected_entities: Tuple[Tuple[str, str], ...]  # ((label, exact_text), ...)
    expected_linked_statute: Optional[str] = None


_INDIAN_NER_SUITE: Tuple[LegalNERGoldCase, ...] = (
    LegalNERGoldCase(
        case_id="ner_ica_s27",
        text=(
            "The post-termination restraint violates Section 27 of the Indian Contract Act, 1872 "
            "and Disputes are subject to the Delhi High Court."
        ),
        expected_entities=(
            ("PROVISION", "Section 27 of the Indian Contract Act, 1872"),
            ("STATUTE", "Indian Contract Act, 1872"),
            ("COURT", "Delhi High Court"),
        ),
        expected_linked_statute="Indian Contract Act, 1872",
    ),
    LegalNERGoldCase(
        case_id="ner_balco_seat",
        text=(
            "Arbitration under the Arbitration and Conciliation Act, 1996 seated at New Delhi "
            "pursuant to Bharat Aluminium Co. v. Kaiser Aluminium, (2012) 9 SCC 552."
        ),
        expected_entities=(
            ("STATUTE", "Arbitration and Conciliation Act, 1996"),
            ("PRECEDENT", "Bharat Aluminium Co. v. Kaiser Aluminium, (2012) 9 SCC 552"),
        ),
    ),
    LegalNERGoldCase(
        case_id="ner_dpdp_stamp",
        text=(
            "Data processing shall comply with Section 8(6) of the Digital Personal Data Protection Act, 2023. "
            "Stamp duty under ss. 33 & 35 of the Indian Stamp Act, 1899 applies."
        ),
        expected_entities=(
            ("STATUTE", "Digital Personal Data Protection Act, 2023"),
            ("STATUTE", "Indian Stamp Act, 1899"),
            ("PROVISION", "Section 8(6) of the Digital Personal Data Protection Act, 2023"),
            ("PROVISION", "ss. 33 & 35 of the Indian Stamp Act, 1899"),
        ),
        expected_linked_statute="Digital Personal Data Protection Act, 2023",
    ),
    LegalNERGoldCase(
        case_id="ner_tds_gajanan",
        text=(
            "Fees are subject to Section 194J under the Income-tax Act, 1961. "
            "See AIR 1942 Bom 302 regarding indemnity enforcement in Bombay High Court."
        ),
        expected_entities=(
            ("PROVISION", "Section 194J under the Income-tax Act, 1961"),
            ("STATUTE", "Income-tax Act, 1961"),
            ("PRECEDENT", "AIR 1942 Bom 302"),
            ("COURT", "Bombay High Court"),
        ),
        expected_linked_statute="Income-tax Act, 1961",
    ),
)


def run_contract_nli_benchmark(
    dataset_path: Optional[Path] = None,
    *,
    limit_docs: int = 50,
) -> Dict:
    """Evaluate document-level NLI classification + evidence span localization."""
    if dataset_path is not None and Path(dataset_path).is_file():
        docs: List[ContractNLIDocument] = load_contract_nli_docs(Path(dataset_path))[:limit_docs]
        origin = f"upstream:{dataset_path}"
    else:
        default_test = ROOT / "data" / "datasets" / "contract_nli" / "test.json"
        if default_test.is_file():
            docs = load_contract_nli_docs(default_test)[:limit_docs]
            origin = f"upstream:{default_test}"
        else:
            docs = local_nda_benchmark_suite()
            origin = "local-synthetic"

    preds: List[str] = []
    golds: List[str] = []
    evidence_ious: List[float] = []
    offset_integrity_ok = True

    for doc in docs:
        for ann in doc.annotations:
            try:
                verdict = evaluate_hypothesis_on_text(doc.text, ann.hypothesis_id)
            except KeyError:
                continue
            preds.append(verdict["label"])
            golds.append(ann.label)

            spans = verdict.get("evidence_spans") or []
            for sp in spans:
                if doc.text[sp.char_start : sp.char_end] != sp.text:
                    offset_integrity_ok = False
            if ann.label in {"entailment", "contradiction"} and ann.evidence_spans:
                best_iou = 0.0
                for sp in spans:
                    for gs, ge in ann.evidence_spans:
                        best_iou = max(best_iou, span_iou(sp.char_start, sp.char_end, gs, ge))
                evidence_ious.append(best_iou)

    metrics = compute_classification_metrics(preds, golds, list(NLI_LABELS)) if preds else None
    accuracy = sum(p == g for p, g in zip(preds, golds, strict=True)) / len(preds) if preds else 0.0
    mean_iou = sum(evidence_ious) / len(evidence_ious) if evidence_ious else 0.0

    return {
        "benchmark": "contract_nli",
        "dataset_origin": origin,
        "documents": len(docs),
        "pairs_evaluated": len(preds),
        "accuracy": round(accuracy, 4),
        "macro_f1": round(float(metrics.macro_f1), 4) if metrics else 0.0,
        "mean_evidence_iou": round(mean_iou, 4),
        "evidence_offset_integrity": offset_integrity_ok,
        "per_class": {
            lbl: {k: round(float(v), 4) if isinstance(v, float) else v for k, v in vals.items()}
            for lbl, vals in (metrics.per_class_metrics if metrics else {}).items()
        },
    }


def _evaluate_legalbench_row(row: LegalBenchRow) -> Tuple[bool, str]:
    """Score one LegalBench row via classifier + rule engine + ContractNLI."""
    if row.expected_rule_id:
        clause = Clause(
            clause_id="lb_0",
            text=row.text,
            clause_types=classify_clause(row.text).labels,
        )
        summary = ContractSummary(
            contract_id="lb",
            title="LegalBench",
            file_name="lb.txt",
            contract_type=ContractType.OTHER,
            jurisdiction="India",
        )
        flags = apply_rules([clause], summary)
        fired = {f.rule_id for f in flags}
        return (row.expected_rule_id in fired), f"rules={sorted(fired)}"

    cls = classify_clause(row.text)
    if row.clause_type_hint:
        ok = row.clause_type_hint in cls.labels
        return ok, f"predicted={cls.labels[:3]}"
    return bool(cls.labels), f"predicted={cls.labels[:3]}"


def run_legalbench_benchmark(
    dataset_dir: Optional[Path] = None,
    *,
    max_per_task: int = 100,
) -> Dict:
    """Evaluate contract-relevant LegalBench tasks (unfair_tos, cuad_*, contract_nli_*)."""
    target_dir = Path(dataset_dir) if dataset_dir else (ROOT / "data" / "datasets" / "legalbench")
    rows: List[LegalBenchRow] = []
    if target_dir.is_dir():
        for task_dir in sorted(target_dir.iterdir()):
            tsv = task_dir / "test.tsv"
            if task_dir.is_dir() and tsv.is_file():
                rows.extend(load_tsv_task(tsv, task_name=task_dir.name)[:max_per_task])
        origin = f"upstream:{target_dir}" if rows else "local-synthetic"
    else:
        origin = "local-synthetic"

    if not rows:
        rows = local_legalbench_benchmark_suite()

    per_task: Dict[str, Dict[str, int]] = {}
    passed = 0
    for row in rows:
        ok, _ = _evaluate_legalbench_row(row)
        stats = per_task.setdefault(row.task, {"total": 0, "passed": 0})
        stats["total"] += 1
        if ok:
            stats["passed"] += 1
            passed += 1

    return {
        "benchmark": "legalbench",
        "dataset_origin": origin,
        "examples_evaluated": len(rows),
        "passed": passed,
        "accuracy": round(passed / len(rows), 4) if rows else 0.0,
        "per_task": {
            task: {
                **st,
                "accuracy": round(st["passed"] / st["total"], 4) if st["total"] else 0.0,
            }
            for task, st in per_task.items()
        },
    }


def run_opennyai_ner_benchmark() -> Dict:
    """Evaluate OpenNyAI-aligned Indian Legal NER (STATUTE, PROVISION, COURT, PRECEDENT)."""
    tp = fp = fn = 0
    offset_ok = True
    provision_links_ok = 0
    provision_links_total = 0

    for case in _INDIAN_NER_SUITE:
        found = extract_indian_legal_entities(case.text)
        for ent in found:
            if case.text[ent.start_char : ent.end_char] != ent.text:
                offset_ok = False
        pred_pairs = {(e.label, e.text) for e in found}
        gold_pairs = set(case.expected_entities)
        tp += len(pred_pairs & gold_pairs)
        fp += len(pred_pairs - gold_pairs)
        fn += len(gold_pairs - pred_pairs)

        if case.expected_linked_statute:
            provision_links_total += 1
            links = normalize_legal_provisions(case.text)
            if any(lk.get("statute") == case.expected_linked_statute for lk in links):
                provision_links_ok += 1

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {
        "benchmark": "opennyai_indian_legal_ner",
        "dataset_origin": "local-synthetic",
        "cases_evaluated": len(_INDIAN_NER_SUITE),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "offset_integrity": offset_ok,
        "provision_statute_links": f"{provision_links_ok}/{provision_links_total}",
    }


def run_all_benchmarks(
    *,
    contract_nli_path: Optional[Path] = None,
    legalbench_dir: Optional[Path] = None,
) -> Dict:
    """Execute ContractNLI, LegalBench, and OpenNyAI NER benchmark suites."""
    cnli = run_contract_nli_benchmark(contract_nli_path)
    lb = run_legalbench_benchmark(legalbench_dir)
    ner = run_opennyai_ner_benchmark()
    return {
        "contract_nli": cnli,
        "legalbench": lb,
        "opennyai_ner": ner,
        "disclaimer": (
            "Entries marked dataset_origin='local-synthetic' are deterministic internal sanity checks, "
            "not external generalization estimates. Supply upstream Stanford ContractNLI JSON and "
            "HazyResearch LegalBench TSVs for full external benchmark measurement."
        ),
    }
