"""ContractNLI dataset loader (stanfordnlp/contract-nli JSON schema).

Reads upstream ContractNLI splits (``train.json``, ``dev.json``, ``test.json``)
containing ``documents`` (with sentence ``spans`` and per-hypothesis
``annotations``) and ``labels`` (the 17 fixed hypotheses), converting rows either
into full document-level NLI records or into unified :class:`TrainingExample`
clause examples.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Tuple

from nlp.datasets.unified import TrainingExample, write_jsonl
from nlp.taxonomy import map_contractnli_label

_UPSTREAM_CHOICE_MAP = {
    "Entailment": "entailment",
    "Contradiction": "contradiction",
    "NotMentioned": "not_mentioned",
    "entailment": "entailment",
    "contradiction": "contradiction",
    "not_mentioned": "not_mentioned",
}


@dataclass(frozen=True)
class ContractNLIAnnotation:
    """One labeled hypothesis verdict on a document."""

    hypothesis_id: str
    label: str  # "entailment" | "contradiction" | "not_mentioned"
    evidence_spans: Tuple[Tuple[int, int], ...] = ()  # char offsets into document text
    evidence_span_indices: Tuple[int, ...] = ()


@dataclass(frozen=True)
class ContractNLIDocument:
    """One NDA document plus its ground-truth ContractNLI hypothesis verdicts."""

    doc_id: str
    title: str
    text: str
    split: str
    annotations: List[ContractNLIAnnotation] = field(default_factory=list)
    is_synthetic: bool = False


def infer_split(path: Path) -> str:
    """Infer split name conservatively from filename (never leaks test into train)."""
    stem = Path(path).stem.lower()
    if "test" in stem:
        return "test"
    if "dev" in stem or "val" in stem:
        return "dev"
    if "train" in stem:
        return "train"
    return "unknown"


def load_documents(json_path: Path) -> List[ContractNLIDocument]:
    """Load upstream StanfordNLP ``contract-nli`` JSON split into documents."""
    path = Path(json_path)
    split = infer_split(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    docs: List[ContractNLIDocument] = []

    for doc in payload.get("documents", []):
        text = doc.get("text") or ""
        raw_spans = doc.get("spans") or []
        annotations_raw = doc.get("annotation_sets") or []
        # Upstream stores list of annotation sets where annotations are keyed by hyp id.
        ann_map: Dict[str, dict] = {}
        if isinstance(annotations_raw, list) and annotations_raw:
            ann_map = (annotations_raw[0].get("annotations") or {}) if isinstance(annotations_raw[0], dict) else {}
        elif isinstance(doc.get("annotations"), list):
            for entry in doc["annotations"]:
                hid = entry.get("hypothesis_id")
                if hid:
                    ann_map[hid] = entry

        parsed_anns: List[ContractNLIAnnotation] = []
        for hid, entry in ann_map.items():
            choice = entry.get("choice") or entry.get("label") or "NotMentioned"
            norm_label = _UPSTREAM_CHOICE_MAP.get(choice, "not_mentioned")
            span_indices = tuple(int(i) for i in (entry.get("spans") or entry.get("evidence") or []))
            char_spans: List[Tuple[int, int]] = []
            for idx in span_indices:
                if 0 <= idx < len(raw_spans):
                    pair = raw_spans[idx]
                    if isinstance(pair, (list, tuple)) and len(pair) == 2:
                        char_spans.append((int(pair[0]), int(pair[1])))
            parsed_anns.append(
                ContractNLIAnnotation(
                    hypothesis_id=hid,
                    label=norm_label,
                    evidence_spans=tuple(char_spans),
                    evidence_span_indices=span_indices,
                )
            )

        doc_id = str(doc.get("id") or len(docs))
        title = str(doc.get("file_name") or f"contract_nli_{doc_id}")
        docs.append(
            ContractNLIDocument(
                doc_id=doc_id,
                title=title,
                text=text,
                split=split,
                annotations=parsed_anns,
                is_synthetic=False,
            )
        )
    return docs


def iter_examples(json_path: Path) -> Iterator[TrainingExample]:
    """Yield unified clause-level :class:`TrainingExample` spans from ContractNLI."""
    docs = load_documents(json_path)
    for doc in docs:
        for ann in doc.annotations:
            if ann.label not in {"entailment", "contradiction"}:
                continue
            category = map_contractnli_label(ann.hypothesis_id) or "Confidentiality"
            if ann.evidence_spans:
                snippet = " ".join(
                    doc.text[s:e].strip()
                    for s, e in ann.evidence_spans
                    if 0 <= s < e <= len(doc.text)
                )
            else:
                snippet = ""
            snippet = re.sub(r"\s+", " ", snippet).strip()
            if not snippet:
                continue
            yield TrainingExample(
                example_id=f"cnli_{doc.doc_id}_{ann.hypothesis_id}",
                source="contract_nli",
                contract_id=doc.doc_id,
                text=snippet[:1500],
                category=category,
                spans=[
                    {"start": s, "end": e, "label": ann.hypothesis_id}
                    for s, e in ann.evidence_spans
                ],
                metadata={
                    "hypothesis_id": ann.hypothesis_id,
                    "nli_label": ann.label,
                    "title": doc.title,
                    "split": doc.split,
                },
            )


def build_corpus(json_paths: List[Path], out_path: Path) -> int:
    """Write normalized ContractNLI training/eval examples to JSONL."""
    rows: List[TrainingExample] = []
    for p in json_paths:
        rows.extend(iter_examples(Path(p)))
    return write_jsonl(rows, out_path)


def local_nda_benchmark_suite() -> List[ContractNLIDocument]:
    """Curated offline synthetic NDA sanity suite (explicitly tagged non-upstream)."""
    doc1 = (
        "MUTUAL NON-DISCLOSURE AGREEMENT\n\n"
        "1. Definition of Confidential Information\n"
        "Confidential Information means all business, financial, and technical data disclosed "
        "by the Disclosing Party, whether orally or in writing, even if not marked or labeled "
        "as confidential.\n\n"
        "2. Use & Exclusions\n"
        "Receiving Party shall not use Confidential Information for any purpose other than "
        "evaluating the proposed partnership. Confidential Information excludes information that "
        "enters the public domain through no fault of Receiving Party, or is independently developed "
        "without access to Confidential Information.\n\n"
        "3. Compelled Disclosure & Return\n"
        "If required by applicable law or a court order, Receiving Party shall provide prompt "
        "prior written notice before making disclosure. Upon request, Receiving Party shall "
        "promptly return or destroy all Confidential Information.\n\n"
        "4. No License & Survival\n"
        "Nothing in this Agreement shall be construed as granting any license to Intellectual Property. "
        "Obligations of confidentiality shall survive termination of this Agreement for three years.\n"
    )
    doc2 = (
        "RESTRICTIVE ONE-WAY NDA\n\n"
        "1. Scope\n"
        "All Confidential Information shall be expressly identified in writing as Confidential. "
        "Oral disclosures shall not constitute Confidential Information.\n\n"
        "2. Restrictions\n"
        "Receiving Party shall not reverse engineer, decompile, or disassemble any Software, "
        "and shall not copy any Confidential Information. Confidential Information is provided 'as is' "
        "without any warranty as to accuracy.\n\n"
        "3. No Transaction Obligation\n"
        "This Agreement does not obligate either party to enter into any further transaction.\n"
    )

    def _span(doc: str, phrase: str) -> Tuple[Tuple[int, int], ...]:
        idx = doc.find(phrase)
        return ((idx, idx + len(phrase)),) if idx != -1 else ()

    return [
        ContractNLIDocument(
            doc_id="local_nda_1",
            title="Mutual NDA (Synthetic)",
            text=doc1,
            split="local-synthetic",
            is_synthetic=True,
            annotations=[
                ContractNLIAnnotation(
                    "nda-1",
                    "contradiction",
                    _span(
                        doc1,
                        "Confidential Information means all business, financial, and technical data disclosed "
                        "by the Disclosing Party, whether orally or in writing, even if not marked or labeled "
                        "as confidential.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-3",
                    "entailment",
                    _span(
                        doc1,
                        "Confidential Information means all business, financial, and technical data disclosed "
                        "by the Disclosing Party, whether orally or in writing, even if not marked or labeled "
                        "as confidential.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-4",
                    "entailment",
                    _span(
                        doc1,
                        "Receiving Party shall not use Confidential Information for any purpose other than "
                        "evaluating the proposed partnership.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-7",
                    "entailment",
                    _span(
                        doc1,
                        "If required by applicable law or a court order, Receiving Party shall provide prompt "
                        "prior written notice before making disclosure.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-8",
                    "entailment",
                    _span(
                        doc1,
                        "Confidential Information excludes information that enters the public domain through "
                        "no fault of Receiving Party, or is independently developed without access to "
                        "Confidential Information.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-10",
                    "entailment",
                    _span(
                        doc1,
                        "Confidential Information excludes information that enters the public domain through "
                        "no fault of Receiving Party, or is independently developed without access to "
                        "Confidential Information.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-11",
                    "entailment",
                    _span(doc1, "Upon request, Receiving Party shall promptly return or destroy all Confidential Information."),
                ),
                ContractNLIAnnotation(
                    "nda-12",
                    "entailment",
                    _span(doc1, "Nothing in this Agreement shall be construed as granting any license to Intellectual Property."),
                ),
                ContractNLIAnnotation(
                    "nda-13",
                    "entailment",
                    _span(doc1, "Obligations of confidentiality shall survive termination of this Agreement for three years."),
                ),
                ContractNLIAnnotation("nda-5", "not_mentioned"),
                ContractNLIAnnotation("nda-14", "not_mentioned"),
            ],
        ),
        ContractNLIDocument(
            doc_id="local_nda_2",
            title="Restrictive One-Way NDA (Synthetic)",
            text=doc2,
            split="local-synthetic",
            is_synthetic=True,
            annotations=[
                ContractNLIAnnotation(
                    "nda-1",
                    "entailment",
                    _span(doc2, "All Confidential Information shall be expressly identified in writing as Confidential."),
                ),
                ContractNLIAnnotation(
                    "nda-2",
                    "contradiction",
                    _span(
                        doc2,
                        "Receiving Party shall not reverse engineer, decompile, or disassemble any Software, "
                        "and shall not copy any Confidential Information.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-3",
                    "contradiction",
                    _span(doc2, "Oral disclosures shall not constitute Confidential Information."),
                ),
                ContractNLIAnnotation(
                    "nda-5",
                    "entailment",
                    _span(
                        doc2,
                        "Receiving Party shall not reverse engineer, decompile, or disassemble any Software, "
                        "and shall not copy any Confidential Information.",
                    ),
                ),
                ContractNLIAnnotation(
                    "nda-16",
                    "entailment",
                    _span(doc2, "Confidential Information is provided 'as is' without any warranty as to accuracy."),
                ),
                ContractNLIAnnotation(
                    "nda-17",
                    "entailment",
                    _span(doc2, "This Agreement does not obligate either party to enter into any further transaction."),
                ),
                ContractNLIAnnotation("nda-8", "not_mentioned"),
            ],
        ),
    ]
