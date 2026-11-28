"""OpenNyAI-compatible Indian legal entity extractor (STATUTE, PROVISION, COURT, PRECEDENT).

Deterministic regex-first implementation aligned with the OpenNyAI / InLegalNER
14-label legal tag scheme so every Indian commercial contract surfaces statutes,
statutory sections, courts/tribunals, and judicial precedents offline without
requiring large external transformer weights.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from app.models.schemas import Entity

# Canonical Indian Acts / Codes (sorted longest-first at scan time).
KNOWN_INDIAN_STATUTES: Tuple[str, ...] = (
    "Digital Personal Data Protection Act, 2023",
    "Digital Personal Data Protection Act",
    "Arbitration and Conciliation Act, 1996",
    "Arbitration and Conciliation Act",
    "Insolvency and Bankruptcy Code, 2016",
    "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "Bharatiya Sakshya Adhiniyam, 2023",
    "Bharatiya Nyaya Sanhita, 2023",
    "Payment and Settlement Systems Act, 2007",
    "Integrated Goods and Services Tax Act, 2017",
    "Central Goods and Services Tax Act, 2017",
    "State Goods and Services Tax Act, 2017",
    "Goods and Services Tax Act, 2017",
    "Foreign Exchange Management Act, 1999",
    "Information Technology Act, 2000",
    "Transfer of Property Act, 1882",
    "Negotiable Instruments Act, 1881",
    "Consumer Protection Act, 2019",
    "Code of Civil Procedure, 1908",
    "Code of Criminal Procedure, 1973",
    "Indian Contract Act, 1872",
    "Indian Contract Act",
    "Indian Evidence Act, 1872",
    "Specific Relief Act, 1963",
    "Indian Stamp Act, 1899",
    "Indian Stamp Act",
    "Maharashtra Stamp Act, 1958",
    "Maharashtra Stamp Act",
    "Karnataka Stamp Act, 1957",
    "Karnataka Stamp Act",
    "Delhi Stamp Act",
    "Gujarat Stamp Act",
    "Tamil Nadu Stamp Act",
    "West Bengal Stamp Act",
    "Income-tax Act, 1961",
    "Income Tax Act, 1961",
    "Income Tax Act",
    "Companies Act, 2013",
    "Companies Act, 1956",
    "Companies Act",
    "Competition Act, 2002",
    "Indian Penal Code, 1860",
    "Trade Marks Act, 1999",
    "Registration Act, 1908",
    "Limitation Act, 1963",
    "Copyright Act, 1957",
    "Patents Act, 1970",
    "Designs Act, 2000",
    "DPDP Act, 2023",
    "DPDP Act",
    "IT Act, 2000",
    "CGST Act",
    "IGST Act",
    "SGST Act",
)

# General fallback pattern for Indian/Commonwealth statutes with enactment year.
GENERIC_ACT_RE = re.compile(
    r"\b(?:the\s+)?([A-Z][A-Za-z&'-]+(?:\s+(?:of|and|for|on|to|[A-Z][A-Za-z&'-]+)){0,6}\s+(?:Act|Code|Rules|Regulations),\s*(?:18|19|20)\d{2})\b"
)

# Statutory provisions: Sections / Sub-sections / Articles / Order-Rule references.
_PROVISION_OF_STATUTE_RE = re.compile(
    r"\b((?:Sections?|ss?\.|Article|Articles)\s+"
    r"\d+[A-Za-z]*(?:\([0-9A-Za-z]+\))*"
    r"(?:\s*(?:,|&|and|to|–|-)\s*\d+[A-Za-z]*(?:\([0-9A-Za-z]+\))*)*"
    r"(?:\s+(?:of|under)\s+(?:the\s+)?(?:[A-Z][A-Za-z0-9\-&.,\s]{3,80}?(?:Act|Code|Constitution|Cr\.P\.C\.|CPC|IPC|DPDP|FEMA|IBC)(?:,\s*(?:18|19|20)\d{2})?))?)",
)

_ORDER_RULE_RE = re.compile(
    r"\bOrder\s+[IVXLCDM]+\s+Rule\s+\d+[A-Za-z]?\b"
)

# Clauses mentioning Sections/s. within contract agreements vs statutes:
# "Section 7.1 of this Agreement" is a contract cross-reference, not a statutory PROVISION.
_CONTRACT_SELF_REF_RE = re.compile(
    r"\b(?:this\s+agreement|this\s+contract|hereof|thereof|schedule|annexure|exhibit)\b",
    re.IGNORECASE,
)

# Strong statutory cues for standalone section tokens ("Section 194C", "ss. 33 & 35").
_STATUTE_SECTION_HINT_RE = re.compile(
    r"\b(?:ss\.|s\.|article|194[a-z]?|40\(a\)|80[a-z]|act|code|constitution|cr\.p\.c\.|cpc|ipc|fema|ibc|dpdp|tds|stamp|indemnity)\b",
    re.IGNORECASE,
)

# Courts & Indian/international arbitral institutions recognized in contracts/judgments.
KNOWN_COURTS: Tuple[str, ...] = (
    "Supreme Court of India",
    "High Court of Judicature at Bombay",
    "High Court of Judicature at Madras",
    "High Court of Judicature at Allahabad",
    "High Court of Delhi",
    "High Court of Karnataka",
    "Bombay High Court",
    "Delhi High Court",
    "Madras High Court",
    "Calcutta High Court",
    "Karnataka High Court",
    "Gujarat High Court",
    "Telangana High Court",
    "National Company Law Appellate Tribunal",
    "National Company Law Tribunal",
    "Mumbai Centre for International Arbitration",
    "Delhi International Arbitration Centre",
    "New Delhi International Arbitration Centre",
    "Singapore International Arbitration Centre",
    "London Court of International Arbitration",
    "ICC International Court of Arbitration",
    "NCLAT",
    "NCLT",
    "NDIAC",
    "MCIA",
    "DIAC",
    "SIAC",
    "LCIA",
)

GENERIC_COURT_RE = re.compile(
    r"\b(?:(?:the\s+)?(?:High\s+Court\s+of\s+[A-Z][A-Za-z]+|[A-Z][A-Za-z]+\s+High\s+Court)|"
    r"courts?\s+(?:at|in|of)\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)?)\b"
)

# Judicial precedent citations (Indian reporters + bounded Party v. Party format).
PRECEDENT_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b[A-Z][A-Za-z0-9.&'-]+(?: [A-Za-z0-9.&'-]+){0,4} (?:v\.|vs\.?) "
        r"[A-Z][A-Za-z0-9.&'-]+(?: [A-Za-z0-9.&'-]+){0,4}"
        r"(?:, (?:\(\d{4}\) \d+ [A-Za-z]+ \d+|AIR \d{4} [A-Za-z]+ \d+|\d{4} SCC OnLine [A-Za-z]+ \d+))?"
    ),
    re.compile(r"\(\d{4}\)\s+\d+\s+SCC\s+\d+"),
    re.compile(r"\bAIR\s+\d{4}\s+[A-Z][a-z]{1,8}\s+\d+\b"),
    re.compile(r"\b\d{4}\s+SCC\s+OnLine\s+[A-Z]{2,8}\s+\d+\b"),
)

# Short statute abbreviation expansion matching OpenNyAI normalization.
STATUTE_ALIASES: Dict[str, str] = {
    "ica": "Indian Contract Act, 1872",
    "dpdp act": "Digital Personal Data Protection Act, 2023",
    "dpdp act, 2023": "Digital Personal Data Protection Act, 2023",
    "dpdpa": "Digital Personal Data Protection Act, 2023",
    "it act": "Information Technology Act, 2000",
    "it act, 2000": "Information Technology Act, 2000",
    "ipc": "Indian Penal Code, 1860",
    "cpc": "Code of Civil Procedure, 1908",
    "c.p.c.": "Code of Civil Procedure, 1908",
    "cr.p.c.": "Code of Criminal Procedure, 1973",
    "crpc": "Code of Criminal Procedure, 1973",
    "fema": "Foreign Exchange Management Act, 1999",
    "ibc": "Insolvency and Bankruptcy Code, 2016",
}


def _overlaps(start: int, end: int, intervals: List[Tuple[int, int]]) -> bool:
    return any(start < ie and end > is_ for is_, ie in intervals)


def _scan_statutes(text: str) -> List[Entity]:
    """Extract ``STATUTE`` entities, preferring longer canonical names."""
    entities: List[Entity] = []
    taken: List[Tuple[int, int]] = []
    lowered = text.lower()

    for name in sorted(KNOWN_INDIAN_STATUTES, key=len, reverse=True):
        pat = re.compile(rf"\b{re.escape(name.lower())}\b")
        for m in pat.finditer(lowered):
            if _overlaps(m.start(), m.end(), taken):
                continue
            taken.append((m.start(), m.end()))
            entities.append(
                Entity(
                    text=text[m.start() : m.end()],
                    label="STATUTE",
                    start_char=m.start(),
                    end_char=m.end(),
                    confidence=0.95,
                    source="regex",
                )
            )

    for m in GENERIC_ACT_RE.finditer(text):
        span_text = m.group(1)
        start, end = m.start(1), m.end(1)
        if _overlaps(start, end, taken):
            continue
        taken.append((start, end))
        entities.append(
            Entity(
                text=span_text,
                label="STATUTE",
                start_char=start,
                end_char=end,
                confidence=0.88,
                source="regex",
            )
        )
    return entities


def _scan_provisions(text: str, statute_spans: List[Entity]) -> List[Entity]:
    """Extract statutory ``PROVISION`` spans while ignoring clause cross-refs."""
    entities: List[Entity] = []
    taken: List[Tuple[int, int]] = []

    for m in _ORDER_RULE_RE.finditer(text):
        taken.append((m.start(), m.end()))
        entities.append(
            Entity(
                text=m.group(0),
                label="PROVISION",
                start_char=m.start(),
                end_char=m.end(),
                confidence=0.94,
                source="regex",
            )
        )

    for m in _PROVISION_OF_STATUTE_RE.finditer(text):
        start, end = m.start(1), m.end(1)
        span_text = text[start:end]
        if _overlaps(start, end, taken):
            continue
        # Look locally around the match to reject internal contract references like
        # "Section 4.1 of this Agreement" (decimal subsections are clause refs too).
        window = text[max(0, start - 20) : min(len(text), end + 60)]
        after = text[end : min(len(text), end + 15)]
        if after.startswith(".") and len(after) > 1 and after[1].isdigit():
            continue
        if _CONTRACT_SELF_REF_RE.search(window):
            continue
        has_nearby_statute = any(
            abs(st.start_char - end) <= 120 or (start <= st.start_char <= end + 80)
            for st in statute_spans
        )
        if not (has_nearby_statute or _STATUTE_SECTION_HINT_RE.search(span_text) or _STATUTE_SECTION_HINT_RE.search(window)):
            continue
        taken.append((start, end))
        entities.append(
            Entity(
                text=span_text,
                label="PROVISION",
                start_char=start,
                end_char=end,
                confidence=0.90,
                source="regex",
            )
        )
    return entities


def _scan_courts(text: str) -> List[Entity]:
    """Extract ``COURT`` entities for Indian courts and arbitral institutions."""
    entities: List[Entity] = []
    taken: List[Tuple[int, int]] = []

    for name in sorted(KNOWN_COURTS, key=len, reverse=True):
        flags = 0 if name.isupper() else re.IGNORECASE
        pat = re.compile(rf"\b{re.escape(name)}\b", flags)
        for m in pat.finditer(text):
            if _overlaps(m.start(), m.end(), taken):
                continue
            taken.append((m.start(), m.end()))
            entities.append(
                Entity(
                    text=m.group(0),
                    label="COURT",
                    start_char=m.start(),
                    end_char=m.end(),
                    confidence=0.92,
                    source="regex",
                )
            )

    for m in GENERIC_COURT_RE.finditer(text):
        start, end = m.start(), m.end()
        if _overlaps(start, end, taken):
            continue
        taken.append((start, end))
        entities.append(
            Entity(
                text=m.group(0),
                label="COURT",
                start_char=start,
                end_char=end,
                confidence=0.86,
                source="regex",
            )
        )
    return entities


def _scan_precedents(text: str) -> List[Entity]:
    """Extract Indian case-law ``PRECEDENT`` citations."""
    entities: List[Entity] = []
    taken: List[Tuple[int, int]] = []
    for pat in PRECEDENT_PATTERNS:
        for m in pat.finditer(text):
            start, end = m.start(), m.end()
            val = m.group(0).strip()
            if not val or _overlaps(start, end, taken):
                continue
            # Trim trailing whitespace without shifting start.
            trim_len = len(val)
            real_end = start + trim_len
            taken.append((start, real_end))
            entities.append(
                Entity(
                    text=text[start:real_end],
                    label="PRECEDENT",
                    start_char=start,
                    end_char=real_end,
                    confidence=0.88,
                    source="regex",
                )
            )
    return entities


def normalize_legal_provisions(text: str) -> List[Dict[str, Optional[str]]]:
    """Link detected ``PROVISION`` strings to their canonical ``STATUTE`` name.

    Inspired by OpenNyAI's post-NER provision normalization, pairing e.g.
    ``Section 27`` with ``Indian Contract Act, 1872`` when co-occurring nearby.
    """
    statutes = _scan_statutes(text)
    provisions = _scan_provisions(text, statutes)
    out: List[Dict[str, Optional[str]]] = []
    for prov in provisions:
        linked_statute: Optional[str] = None
        for st in statutes:
            if st.start_char >= prov.start_char and st.start_char <= prov.end_char + 80:
                linked_statute = st.text
                break
        if linked_statute is None:
            for alias, canonical in STATUTE_ALIASES.items():
                if re.search(rf"\b{re.escape(alias)}\b", prov.text.lower()):
                    linked_statute = canonical
                    break
        if linked_statute is None and statutes:
            # Closest statute in the same clause/passage
            nearest = min(statutes, key=lambda s: abs(s.start_char - prov.end_char))
            if abs(nearest.start_char - prov.end_char) <= 180:
                linked_statute = nearest.text
        out.append({"provision": prov.text, "statute": linked_statute})
    return out


def extract_indian_legal_entities(text: str) -> List[Entity]:
    """Return STATUTE, PROVISION, COURT, and PRECEDENT entities for ``text``."""
    if not text or not text.strip():
        return []
    statutes = _scan_statutes(text)
    provisions = _scan_provisions(text, statutes)
    courts = _scan_courts(text)
    precedents = _scan_precedents(text)
    return statutes + provisions + courts + precedents
