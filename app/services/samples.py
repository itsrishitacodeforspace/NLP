"""Curated synthetic contract corpus loader and safe lookup service."""
from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.core.config import PROJECT_ROOT
from app.core.logging import get_logger
from app.models.schemas import (
    ContractType,
    SampleCategorySummary,
    SampleContractDetail,
    SampleContractListResponse,
    SampleContractSummary,
)

logger = get_logger()

SAMPLES_ROOT = PROJECT_ROOT / "data" / "fake_contracts"
SAMPLES_INDEX = SAMPLES_ROOT / "contracts_index.json"

_CATEGORY_DESCRIPTIONS: Dict[str, str] = {
    "MSA": "Master Services Agreements with SLA, indemnity, liability, and arbitration clauses.",
    "NDA": "Mutual Non-Disclosure Agreements with confidentiality carve-outs and term limits.",
    "Employment": "Executive and staff agreements testing Indian Contract Act §27 restraints.",
    "Vendor": "Procurement and supply-chain contracts covering GST, TDS, and delivery SLAs.",
    "Lease": "Commercial office and facility leases with lock-in, escalation, and stamp duty.",
    "Service": "SaaS and managed cloud agreements including DPDP Act 2023 obligations.",
    "SPA": "Share Purchase Agreements covering indemnities, reps & warranties, and closings.",
    "Consulting": "Strategic advisory agreements covering IP ownership and termination rights.",
}


def _contract_type_for_category(category: str) -> ContractType:
    """Map synthetic corpus category names onto internal ContractType values."""
    lookup = {ct.value.lower(): ct for ct in ContractType}
    return lookup.get(category.strip().lower(), ContractType.OTHER)


@lru_cache(maxsize=1)
def _load_index(
    index_path: str = str(SAMPLES_INDEX),
) -> Tuple[Tuple[SampleContractSummary, Path], ...]:
    """Load and allowlist synthetic sample entries from disk."""
    path = Path(index_path)
    root = path.parent.resolve()
    if not path.is_file():
        return ()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Failed to read synthetic contracts index {}: {}", path, exc)
        return ()

    entries: List[Tuple[SampleContractSummary, Path]] = []
    for item in raw if isinstance(raw, list) else []:
        category = str(item.get("category") or "").strip()
        try:
            index = int(item.get("index"))
        except (TypeError, ValueError):
            continue
        file_name = str(item.get("file_name") or "").strip()
        rel_raw = str(item.get("file_path") or "").strip()
        if not category or not file_name:
            continue
        candidate = (PROJECT_ROOT / rel_raw).resolve() if rel_raw else (root / category.lower() / file_name).resolve()
        if not candidate.is_relative_to(root):
            logger.warning("Skipping out-of-root synthetic sample entry: {}", rel_raw)
            continue
        summary = SampleContractSummary(
            sample_id=f"{category.lower()}_{index:02d}",
            title=str(item.get("title") or file_name),
            category=category,
            index=index,
            party_1=str(item.get("party_1") or ""),
            party_2=str(item.get("party_2") or ""),
            effective_date=str(item.get("effective_date") or ""),
            city=str(item.get("city") or ""),
            state=str(item.get("state") or ""),
            has_uncapped_liability=bool(item.get("has_uncapped_liability", False)),
            auto_renew=bool(item.get("auto_renew", False)),
            arbitration_seat=str(item.get("arbitration_seat") or ""),
            arbitration_venue=str(item.get("arbitration_venue") or ""),
            governing_law=str(item.get("governing_law") or ""),
            clause_count=int(item.get("clause_count") or 0),
            file_name=file_name,
        )
        entries.append((summary, candidate))
    return tuple(entries)


def list_samples(
    *,
    category: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 240,
    offset: int = 0,
) -> SampleContractListResponse:
    """Return curated synthetic contracts filtered by category or search text."""
    all_entries = [summary for summary, _ in _load_index()]
    counts = Counter(entry.category for entry in all_entries)
    categories = [
        SampleCategorySummary(
            category=cat,
            count=count,
            description=_CATEGORY_DESCRIPTIONS.get(cat, ""),
        )
        for cat, count in counts.items()
    ]

    filtered = all_entries
    if category and category.strip().lower() != "all":
        wanted = category.strip().lower()
        filtered = [entry for entry in filtered if entry.category.lower() == wanted]
    if search and search.strip():
        needle = search.strip().lower()
        filtered = [
            entry
            for entry in filtered
            if needle in entry.title.lower()
            or needle in entry.party_1.lower()
            or needle in entry.party_2.lower()
            or needle in entry.city.lower()
            or needle in entry.state.lower()
            or needle in entry.arbitration_seat.lower()
        ]

    total = len(filtered)
    sliced = filtered[offset : offset + limit]
    return SampleContractListResponse(total=total, categories=categories, samples=sliced)


def get_sample_detail(sample_id: str) -> Optional[SampleContractDetail]:
    """Return metadata and full text for an allowlisted synthetic contract."""
    loaded = _load_sample_record(sample_id)
    if loaded is None:
        return None
    summary, path = loaded
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("Could not read synthetic sample {}: {}", path, exc)
        return None
    return SampleContractDetail(**summary.model_dump(), content=content)


def read_sample_payload(sample_id: str) -> Optional[Tuple[SampleContractSummary, ContractType, bytes]]:
    """Return summary, inferred ContractType, and UTF-8 bytes for analysis."""
    loaded = _load_sample_record(sample_id)
    if loaded is None:
        return None
    summary, path = loaded
    try:
        contents = path.read_bytes()
    except OSError as exc:
        logger.warning("Could not read synthetic sample bytes {}: {}", path, exc)
        return None
    return summary, _contract_type_for_category(summary.category), contents


def _load_sample_record(sample_id: str) -> Optional[Tuple[SampleContractSummary, Path]]:
    normalized = sample_id.strip().lower()
    for summary, path in _load_index():
        if summary.sample_id == normalized and path.is_file():
            return summary, path
    return None
