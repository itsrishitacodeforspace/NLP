"""Optional transformer + OpenNyAI (``en_legal_ner_trf``) NER enrichment adapters.

Both adapters are gated behind explicit settings (``enable_ml_encoder`` and
``enable_opennyai_ner``, defaulting to ``False``) and degrade cleanly to the
existing entity list when optional packages or weights are absent.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from app.models.schemas import Entity

try:  # pragma: no cover - optional heavy dependency
    from transformers import AutoModelForTokenClassification, AutoTokenizer  # type: ignore

    _TRANSFORMERS_AVAILABLE = True
except Exception:  # pragma: no cover
    _TRANSFORMERS_AVAILABLE = False


# Mapping from OpenNyAI 14-label legal NER schema (`en_legal_ner_trf` /
# `opennyai`) into BharatContract AI canonical entity labels.
OPENNYAI_LABEL_MAP: Dict[str, str] = {
    "COURT": "COURT",
    "STATUTE": "STATUTE",
    "PROVISION": "PROVISION",
    "PRECEDENT": "PRECEDENT",
    "CASE_NUMBER": "CASE_NUMBER",
    "PETITIONER": "PARTY",
    "RESPONDENT": "PARTY",
    "ORG": "ORG",
    "GPE": "JURISDICTION_CITY",
    "DATE": "DATE",
    "JUDGE": "JUDGE",
    "LAWYER": "LAWYER",
    "WITNESS": "WITNESS",
    "OTHER_PERSON": "PERSON",
}

_MODEL = None
_TOKENIZER = None
_OPENNYAI_NLP = None


def map_opennyai_entities(raw_entities: List[dict]) -> List[Entity]:
    """Normalise raw ``(text, label, start_char, end_char)`` dicts from OpenNyAI.

    Separated from spaCy model loading so the label-mapping contract is unit
    tested without needing ``en_legal_ner_trf`` weights downloaded.
    """
    mapped: List[Entity] = []
    for item in raw_entities:
        raw_label = str(item.get("label") or "").strip().upper()
        canonical = OPENNYAI_LABEL_MAP.get(raw_label)
        text = str(item.get("text") or "").strip()
        if not canonical or not text:
            continue
        mapped.append(
            Entity(
                text=text,
                label=canonical,
                start_char=item.get("start_char"),
                end_char=item.get("end_char"),
                confidence=float(item.get("confidence", 0.85)),
                source="opennyai",
            )
        )
    return mapped


def _load_opennyai_nlp():  # pragma: no cover - external spaCy model wheel
    global _OPENNYAI_NLP
    if _OPENNYAI_NLP is not None:
        return _OPENNYAI_NLP
    import spacy

    from app.core.config import get_settings

    settings = get_settings()
    _OPENNYAI_NLP = spacy.load(settings.opennyai_ner_model)
    return _OPENNYAI_NLP


def enrich_entities_with_opennyai(
    text: str,
    *,
    existing: List[Entity],
    force: bool = False,
) -> List[Entity]:
    """Append Indian legal entities detected by OpenNyAI's spaCy model.

    No-ops cleanly when ``enable_opennyai_ner`` is False or ``en_legal_ner_trf``
    is not installed in the active Python environment.
    """
    if not text or not text.strip():
        return existing
    from app.core.config import get_settings

    settings = get_settings()
    if not force and not settings.enable_opennyai_ner:
        return existing

    try:  # pragma: no cover - requires en_legal_ner_trf wheel
        nlp = _load_opennyai_nlp()
        doc = nlp(text[:100_000])
        raw = [
            {
                "text": ent.text,
                "label": ent.label_,
                "start_char": ent.start_char,
                "end_char": ent.end_char,
                "confidence": 0.88,
            }
            for ent in doc.ents
        ]
        seen = {(e.label, e.text.lower()) for e in existing}
        for ent in map_opennyai_entities(raw):
            key = (ent.label, ent.text.lower())
            if key in seen:
                continue
            seen.add(key)
            existing.append(ent)
    except Exception:
        return existing
    return existing


def _load_model() -> None:  # pragma: no cover
    global _MODEL, _TOKENIZER
    if _MODEL is not None:
        return
    from app.core.config import get_settings

    settings = get_settings()
    model_name = settings.ner_model
    _TOKENIZER = AutoTokenizer.from_pretrained(model_name, cache_dir=settings.hf_home)
    _MODEL = AutoModelForTokenClassification.from_pretrained(
        model_name,
        cache_dir=settings.hf_home,
        ignore_mismatched_sizes=True,
    )
    _MODEL.eval()


def enrich_entities_with_deberta(
    text: str,
    *,
    existing: List[Entity],
    force: bool = False,
) -> List[Entity]:
    """Append PARTY/ORG/DATE/STATUTE/COURT entities from a token classifier."""
    if not _TRANSFORMERS_AVAILABLE or not text or not text.strip():
        return existing
    from app.core.config import get_settings

    settings = get_settings()
    if not force and not settings.enable_ml_encoder:
        return existing
    try:
        _load_model()
    except Exception:
        return existing

    allowed = {"PARTY", "ORG", "DATE", "STATUTE", "PROVISION", "COURT", "PRECEDENT"}
    try:  # pragma: no cover
        import torch

        tokens = _TOKENIZER(
            text, return_tensors="pt", truncation=True, max_length=512, padding=True
        )
        with torch.no_grad():
            logits = _MODEL(**tokens).logits
        predictions = torch.argmax(logits, dim=-1)[0].cpu().tolist()
        id2label: Optional[dict] = getattr(_MODEL.config, "id2label", None) or {}
        offsets = _TOKENIZER(
            text, return_offsets_mapping=True, truncation=True, max_length=512
        )["offset_mapping"][0]
        seen = {(e.label, e.text.lower()) for e in existing}
        for pred, (start, end) in zip(predictions, offsets, strict=False):
            if start == end:
                continue
            label = id2label.get(pred, "O")
            if not label or label == "O":
                continue
            value = label.split("-")[-1]
            if value not in allowed:
                continue
            span = text[start:end]
            key = (value, span.lower())
            if key in seen:
                continue
            seen.add(key)
            existing.append(
                Entity(
                    text=span,
                    label=value,
                    start_char=start,
                    end_char=end,
                    confidence=0.75,
                    source="ner",
                )
            )
    except Exception:
        return existing
    return existing
