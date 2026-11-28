"""Transformer clause classifier backed by InLegalBERT / Legal-DeBERTa.

This module is imported lazily and degrades to ``None`` whenever optional
``transformers`` / ``torch`` dependencies are missing or ``enable_ml_encoder``
is ``False``. It supports:

1. Fine-tuned sequence-classification checkpoints (``models/inlegalbert_clause/``)
   with persisted ``id2label`` mappings (zero random-head noise).
2. Prototype cosine similarity over mean-pooled ``law-ai/InLegalBERT`` embeddings
   when a base encoder checkpoint is available without a fine-tuned head.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from nlp.clause_classification.classifier import CLAUSE_RULES, ClassificationResult
from nlp.taxonomy import INTERNAL_LABELS

try:  # pragma: no cover - optional heavy dependency
    from transformers import (  # type: ignore
        AutoModel,
        AutoModelForSequenceClassification,
        AutoTokenizer,
    )

    _TRANSFORMERS_AVAILABLE = True
except Exception:  # pragma: no cover
    _TRANSFORMERS_AVAILABLE = False


_MODEL = None
_TOKENIZER = None
_MODEL_MODE: Optional[str] = None  # "sequence_cls" | "prototype"
_LABEL_MAP: Optional[List[str]] = None
_PROTOTYPE_MATRIX = None

# Legal-domain prototype prompts derived strictly from canonical internal categories.
CATEGORY_PROTOTYPES: Dict[str, str] = {
    label: (
        f"{label}: "
        + ", ".join(CLAUSE_RULES.get(label, [label.lower()])[:10])
    )
    for label in INTERNAL_LABELS
}


def encoder_available() -> bool:
    """Return True when ``transformers`` can be imported in this environment."""
    return _TRANSFORMERS_AVAILABLE


def _mean_pool(last_hidden_state, attention_mask):  # pragma: no cover - requires torch
    import torch

    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    summed = torch.sum(last_hidden_state * mask, dim=1)
    counts = torch.clamp(mask.sum(dim=1), min=1e-9)
    return torch.nn.functional.normalize(summed / counts, p=2, dim=-1)


def _resolve_model_source(settings) -> tuple[str, bool]:
    """Return ``(model_path_or_id, is_finetuned_checkpoint)``."""
    ckpt = Path(getattr(settings, "inlegalbert_checkpoint_dir", ""))
    if ckpt.is_dir() and (ckpt / "config.json").is_file():
        return str(ckpt), True
    return settings.clause_model, False


def _load_model() -> None:  # pragma: no cover - large download / optional ML
    """Lazy-load either a fine-tuned InLegalBERT head or base encoder prototypes."""
    global _MODEL, _TOKENIZER, _MODEL_MODE, _LABEL_MAP, _PROTOTYPE_MATRIX
    if _MODEL is not None:
        return
    import torch

    from app.core.config import get_settings

    settings = get_settings()
    model_source, is_finetuned = _resolve_model_source(settings)
    _TOKENIZER = AutoTokenizer.from_pretrained(model_source, cache_dir=settings.hf_home)

    if is_finetuned:
        _MODEL = AutoModelForSequenceClassification.from_pretrained(
            model_source,
            cache_dir=settings.hf_home,
        )
        _MODEL.eval()
        id2label = getattr(_MODEL.config, "id2label", None) or {}
        if id2label:
            _LABEL_MAP = [id2label[i] for i in sorted(id2label.keys())]
        else:
            _LABEL_MAP = list(INTERNAL_LABELS)
        _MODEL_MODE = "sequence_cls"
        return

    # Base pre-trained encoder (e.g. law-ai/InLegalBERT): embed canonical prototypes
    # instead of attaching an untrained randomly initialized classification head.
    _MODEL = AutoModel.from_pretrained(model_source, cache_dir=settings.hf_home)
    _MODEL.eval()
    _LABEL_MAP = list(INTERNAL_LABELS)
    proto_texts = [CATEGORY_PROTOTYPES[lbl] for lbl in _LABEL_MAP]
    proto_inputs = _TOKENIZER(
        proto_texts,
        return_tensors="pt",
        truncation=True,
        max_length=128,
        padding=True,
    )
    with torch.no_grad():
        outputs = _MODEL(**proto_inputs)
        _PROTOTYPE_MATRIX = _mean_pool(
            outputs.last_hidden_state, proto_inputs["attention_mask"]
        )
    _MODEL_MODE = "prototype"


def reset_cached_model() -> None:
    """Reset lazy-loaded transformer state (primarily for tests)."""
    global _MODEL, _TOKENIZER, _MODEL_MODE, _LABEL_MAP, _PROTOTYPE_MATRIX
    _MODEL = None
    _TOKENIZER = None
    _MODEL_MODE = None
    _LABEL_MAP = None
    _PROTOTYPE_MATRIX = None


def classify_with_transformer(
    text: str,
    *,
    top_k: int = 3,
    force: bool = False,
) -> Optional[ClassificationResult]:
    """Classify a clause using fine-tuned InLegalBERT or prototype similarity.

    Returns ``None`` whenever optional ML deps are missing, ``enable_ml_encoder``
    is ``False`` (unless ``force=True``), or loading fails.
    """
    if not _TRANSFORMERS_AVAILABLE or not text or not text.strip():
        return None
    from app.core.config import get_settings

    settings = get_settings()
    if not force and not settings.enable_ml_encoder:
        return None

    try:
        _load_model()
    except Exception:
        return None

    try:  # pragma: no cover - requires torch
        import torch

        inputs = _TOKENIZER(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True,
        )
        with torch.no_grad():
            if _MODEL_MODE == "sequence_cls":
                logits = _MODEL(**inputs).logits
                probs = torch.softmax(logits, dim=-1)[0].cpu().tolist()
                ranked = sorted(enumerate(probs), key=lambda kv: -kv[1])[:top_k]
                labels = [_LABEL_MAP[i] for i, _ in ranked if _LABEL_MAP and i < len(_LABEL_MAP)]
                confidence = float(ranked[0][1]) if ranked else 0.0
                return ClassificationResult(
                    labels=labels,
                    confidence=round(confidence, 3),
                    method="inlegalbert",
                )

            outputs = _MODEL(**inputs)
            clause_vec = _mean_pool(outputs.last_hidden_state, inputs["attention_mask"])
            sims = torch.matmul(clause_vec, _PROTOTYPE_MATRIX.T)[0].cpu().tolist()
            # Map cosine similarities in [-1, 1] into monotonic softmax scores.
            scaled = torch.softmax(torch.tensor(sims) * 10.0, dim=0).tolist()
            ranked = sorted(enumerate(scaled), key=lambda kv: -kv[1])[:top_k]
            labels = [_LABEL_MAP[i] for i, _ in ranked if _LABEL_MAP and i < len(_LABEL_MAP)]
            confidence = float(ranked[0][1]) if ranked else 0.0
            return ClassificationResult(
                labels=labels,
                confidence=round(confidence, 3),
                method="inlegalbert_proto",
            )
    except Exception:
        return None


def classify_with_deberta(text: str, *, top_k: int = 3) -> Optional[ClassificationResult]:
    """Backwards-compatible alias for :func:`classify_with_transformer`."""
    return classify_with_transformer(text, top_k=top_k)
