"""Fine-tune law-ai/InLegalBERT on the train-only clause classification corpus.

Split safety: reads only ``data/processed/clause_classifier.csv`` after checking
manifest provenance via ``nlp.datasets.manifest.verify(..., allowed_splits=("train",))``
so held-out test documents never leak into training weights. Requires the
optional ``[ml]`` extra (``torch``, ``transformers``).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS = ROOT / "data" / "processed" / "clause_classifier.csv"
DEFAULT_OUT_DIR = ROOT / "models" / "inlegalbert_clause"
DEFAULT_BASE_MODEL = "law-ai/InLegalBERT"


def load_verified_training_rows(corpus_csv: Path, *, max_rows: int = 0) -> tuple[list[str], list[str], dict]:
    """Load and provenance-check training rows before fitting a model."""
    from nlp.datasets.manifest import verify
    from nlp.taxonomy import INTERNAL_LABELS

    manifest_info = verify(corpus_csv, allowed_splits=("train",), require=True, deep=False)
    valid = set(INTERNAL_LABELS)
    csv.field_size_limit(2**31 - 1)
    texts: list[str] = []
    labels: list[str] = []
    with corpus_csv.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if (row.get("split") or "").strip() != "train":
                raise RuntimeError(f"Non-train row encountered in {corpus_csv}: {row.get('split')!r}")
            text = (row.get("text") or "").strip()
            cat = (row.get("category") or "").strip()
            if not text or cat not in valid:
                continue
            texts.append(text)
            labels.append(cat)
            if max_rows and len(texts) >= max_rows:
                break
    return texts, labels, manifest_info


def train_inlegalbert(
    corpus_csv: Path,
    out_dir: Path,
    *,
    base_model: str = DEFAULT_BASE_MODEL,
    epochs: int = 2,
    batch_size: int = 8,
    lr: float = 2e-5,
    max_length: int = 256,
    max_rows: int = 0,
) -> Path:  # pragma: no cover - requires [ml] extra
    try:
        import torch
        from torch.utils.data import DataLoader, Dataset
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except Exception as exc:
        raise RuntimeError(
            "InLegalBERT training requires the optional [ml] extra (`torch` and `transformers`). "
            "Install with: uv sync --extra ml"
        ) from exc

    from app.core.config import get_settings
    from nlp.datasets.manifest import build_manifest, source_record, write_manifest

    settings = get_settings()
    texts, labels, _ = load_verified_training_rows(corpus_csv, max_rows=max_rows)
    if not texts:
        raise RuntimeError(f"No valid training rows found in {corpus_csv}")

    unique_labels = sorted(set(labels))
    label2id = {lbl: idx for idx, lbl in enumerate(unique_labels)}
    id2label = {idx: lbl for lbl, idx in label2id.items()}

    tokenizer = AutoTokenizer.from_pretrained(base_model, cache_dir=settings.hf_home)
    model = AutoModelForSequenceClassification.from_pretrained(
        base_model,
        cache_dir=settings.hf_home,
        num_labels=len(unique_labels),
        label2id=label2id,
        id2label=id2label,
    )

    class _ClauseDataset(Dataset):
        def __init__(self, items: list[str], targets: list[int]) -> None:
            self.items = items
            self.targets = targets

        def __len__(self) -> int:
            return len(self.items)

        def __getitem__(self, idx: int) -> tuple[str, int]:
            return self.items[idx], self.targets[idx]

    def _collate(batch):
        batch_texts, batch_targets = zip(*batch, strict=True)
        enc = tokenizer(
            list(batch_texts),
            return_tensors="pt",
            truncation=True,
            max_length=max_length,
            padding=True,
        )
        enc["labels"] = torch.tensor(batch_targets, dtype=torch.long)
        return enc

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.train()

    loader = DataLoader(
        _ClauseDataset(texts, [label2id[y] for y in labels]),
        batch_size=batch_size,
        shuffle=True,
        collate_fn=_collate,
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)

    for epoch in range(epochs):
        total_loss = 0.0
        for batch in loader:
            optimizer.zero_grad()
            batch = {k: v.to(device) for k, v in batch.items()}
            loss = model(**batch).loss
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item())
        print(f"Epoch {epoch + 1}/{epochs} avg_loss={total_loss / max(1, len(loader)):.4f}")

    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)
    meta_path = out_dir / "training_metadata.json"
    meta_path.write_text(
        json.dumps(
            {
                "base_model": base_model,
                "row_count": len(texts),
                "label_counts": dict(Counter(labels)),
                "epochs": epochs,
                "lr": lr,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    manifest = build_manifest(
        meta_path,
        sources=[source_record(corpus_csv)],
        command=f"python scripts/train_inlegalbert_classifier.py --base-model {base_model}",
        row_count=len(texts),
        label_counts=dict(Counter(labels)),
        extra={"base_model": base_model, "out_dir": str(out_dir)},
    )
    write_manifest(meta_path, manifest)
    return out_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Fine-tune law-ai/InLegalBERT clause classifier")
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--max-rows", type=int, default=0)
    args = parser.parse_args()

    out = train_inlegalbert(
        args.corpus,
        args.out_dir,
        base_model=args.base_model,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        max_rows=args.max_rows,
    )
    print(f"Saved InLegalBERT checkpoint to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
