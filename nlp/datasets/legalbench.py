"""LegalBench task loader (HazyResearch/legalbench TSV/JSONL suites).

Supports contract-related LegalBench tasks placed under
``data/datasets/legalbench/<task>/{train,test}.tsv`` (or exported HuggingFace
splits), including ``cuad_*``, ``contract_nli_*``, ``maud_*``, ``contract_qa``,
and ``unfair_tos``.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Optional

from nlp.datasets.unified import TrainingExample
from nlp.taxonomy import map_legalbench_task


@dataclass(frozen=True)
class LegalBenchRow:
    """Single LegalBench evaluation/training example."""

    task: str
    index: str
    text: str
    answer: str
    split: str
    clause_type_hint: Optional[str] = None
    expected_rule_id: Optional[str] = None
    metadata: Dict[str, str] = field(default_factory=dict)


def load_tsv_task(tsv_path: Path, *, task_name: Optional[str] = None) -> List[LegalBenchRow]:
    """Load one LegalBench TSV split (``train.tsv`` or ``test.tsv``)."""
    path = Path(tsv_path)
    task = task_name or path.parent.name
    stem = path.stem.lower()
    split = "train" if "train" in stem else ("test" if "test" in stem else "unknown")

    csv.field_size_limit(2**31 - 1)
    rows: List[LegalBenchRow] = []
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for idx, raw in enumerate(reader):
            text = (raw.get("text") or raw.get("contract") or raw.get("clause") or "").strip()
            if not text:
                continue
            answer = (raw.get("answer") or raw.get("label") or "").strip()
            row_id = str(raw.get("index") or idx)
            hint = map_legalbench_task(task, answer)
            rows.append(
                LegalBenchRow(
                    task=task,
                    index=row_id,
                    text=text,
                    answer=answer,
                    split=split,
                    clause_type_hint=hint,
                    metadata={k: str(v) for k, v in raw.items() if k not in {"text", "answer", "index"}},
                )
            )
    return rows


def iter_examples(dataset_dir: Path, *, split: str = "test") -> Iterator[TrainingExample]:
    """Yield unified :class:`TrainingExample` records across downloaded LegalBench tasks."""
    root = Path(dataset_dir)
    if not root.is_dir():
        return
    for task_dir in sorted(root.iterdir()):
        if not task_dir.is_dir():
            continue
        tsv = task_dir / f"{split}.tsv"
        if not tsv.is_file():
            continue
        for row in load_tsv_task(tsv, task_name=task_dir.name):
            if not row.clause_type_hint:
                continue
            yield TrainingExample(
                example_id=f"lb_{row.task}_{row.index}",
                source="legalbench",
                contract_id=f"{row.task}_{row.split}",
                text=row.text[:1500],
                category=row.clause_type_hint,
                spans=[],
                metadata={
                    "task": row.task,
                    "answer": row.answer,
                    "split": row.split,
                },
            )


def local_legalbench_benchmark_suite() -> List[LegalBenchRow]:
    """Built-in synthetic LegalBench-style reasoning sanity suite (non-upstream)."""
    return [
        LegalBenchRow(
            task="unfair_tos",
            index="lb_local_1",
            text="Provider reserves the right to modify these terms at any time at its sole discretion without prior notice to Customer.",
            answer="Unilateral change",
            split="local-synthetic",
            clause_type_hint="Change Control",
            expected_rule_id="RISK_UNFAIR_MOD_001",
        ),
        LegalBenchRow(
            task="unfair_tos",
            index="lb_local_2",
            text="The Supplier's aggregate liability shall be unlimited liability for all damages under this Agreement.",
            answer="Limitation of liability",
            split="local-synthetic",
            clause_type_hint="Limitation of Liability",
            expected_rule_id="RISK_LIABILITY_001",
        ),
        LegalBenchRow(
            task="unfair_tos",
            index="lb_local_3",
            text="Provider may terminate this Agreement at any time without cause in its sole discretion.",
            answer="Unilateral termination",
            split="local-synthetic",
            clause_type_hint="Termination",
            expected_rule_id="RISK_TERM_001",
        ),
        LegalBenchRow(
            task="cuad_governing_law",
            index="lb_local_4",
            text="This Agreement shall be governed by and construed in accordance with the laws of India.",
            answer="Yes",
            split="local-synthetic",
            clause_type_hint="Governing Law",
        ),
        LegalBenchRow(
            task="cuad_cap_on_liability",
            index="lb_local_5",
            text="In no event shall either party's aggregate liability exceed the total fees paid in the preceding 12 months.",
            answer="Yes",
            split="local-synthetic",
            clause_type_hint="Limitation of Liability",
        ),
        LegalBenchRow(
            task="cuad_anti-assignment",
            index="lb_local_6",
            text="Neither party may assign or transfer this Agreement without the prior written consent of the other party.",
            answer="Yes",
            split="local-synthetic",
            clause_type_hint="Assignment",
        ),
        LegalBenchRow(
            task="contract_nli_survival_of_obligations",
            index="lb_local_7",
            text="All confidentiality obligations set forth herein shall survive termination of this Agreement for five (5) years.",
            answer="Entailment",
            split="local-synthetic",
            clause_type_hint="Term and Renewal",
        ),
        LegalBenchRow(
            task="contract_qa",
            index="lb_local_8",
            text="In the event of a personal data breach, the Processor shall notify the Data Fiduciary within 18 hours of discovery.",
            answer="Yes",
            split="local-synthetic",
            clause_type_hint="Data Protection",
            expected_rule_id="RISK_DATA_001",
        ),
    ]
