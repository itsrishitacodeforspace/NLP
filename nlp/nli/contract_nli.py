"""Document-level Natural Language Inference for NDAs inspired by ContractNLI.

Evaluates a contract against the 17 standard confidentiality hypotheses
(entailment / contradiction / not_mentioned), always binding supporting or
contradicting evidence to verbatim spans inside ``Clause.text``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from app.models.schemas import Clause, EvidenceSpan

NLI_LABELS = ("entailment", "contradiction", "not_mentioned")

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass(frozen=True)
class HypothesisSpec:
    """One ContractNLI hypothesis and its entailment/contradiction cue patterns."""

    hypothesis_id: str
    short_description: str
    hypothesis: str
    category: str
    entailment_cues: Tuple[str, ...]
    contradiction_cues: Tuple[str, ...] = ()
    # If any guard cue appears in the same clause when evaluating entailment vs
    # contradiction, prefer balanced check or suppress false-contradiction triggers.
    entailment_overrides_contradiction: bool = True
    counsel_note: str = ""


CONTRACT_NLI_HYPOTHESES: Tuple[HypothesisSpec, ...] = (
    HypothesisSpec(
        hypothesis_id="nda-1",
        short_description="Explicit identification",
        hypothesis="All Confidential Information shall be expressly identified by the Disclosing Party.",
        category="Confidentiality",
        entailment_cues=(
            r"marked\s+(?:as\s+)?['\"]?confidential",
            r"labeled\s+(?:as\s+)?['\"]?confidential",
            r"designated\s+in\s+writing\s+as\s+confidential",
            r"expressly\s+identified\s+(?:in\s+writing\s+)?as\s+confidential",
            r"stamped\s+['\"]?confidential",
        ),
        contradiction_cues=(
            r"whether\s+or\s+not\s+(?:marked|designated|labeled|identified)\s+as\s+confidential",
            r"regardless\s+of\s+whether\s+(?:marked|labeled|designated)",
            r"even\s+if\s+not\s+(?:marked|designated|labeled)",
        ),
        entailment_overrides_contradiction=False,
        counsel_note="Marking rules govern whether unlabeled disclosures are protected.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-2",
        short_description="Permissible internal copies",
        hypothesis="The Receiving Party may copy Confidential Information as necessary for internal evaluation.",
        category="Confidentiality",
        entailment_cues=(
            r"make\s+(?:a\s+reasonable\s+number\s+of\s+)?copies\s+as\s+(?:strictly\s+)?necessary",
            r"may\s+reproduce\s+confidential\s+information\s+for\s+internal",
            r"retain\s+(?:archival|backup)\s+copies",
        ),
        contradiction_cues=(
            r"shall\s+not\s+copy",
            r"not\s+(?:to\s+)?(?:copy|reproduce|duplicate)\s+any\s+confidential",
            r"no\s+copies\s+shall\s+be\s+made",
        ),
        counsel_note="Strict zero-copy clauses conflict with automated enterprise email/backup systems.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-3",
        short_description="Inclusion of verbally conveyed information",
        hypothesis="Confidential Information may include verbally conveyed information.",
        category="Confidentiality",
        entailment_cues=(
            r"whether\s+(?:orally|verbally)",
            r"disclosed\s+orally",
            r"oral\s+or\s+written",
            r"orally\s+or\s+in\s+writing",
            r"in\s+oral,\s+visual,\s+(?:or\s+)?written\s+form",
        ),
        contradiction_cues=(
            r"only\s+information\s+(?:disclosed\s+)?in\s+written\s+form",
            r"oral\s+disclosures?\s+shall\s+not\s+constitute\s+confidential",
            r"shall\s+not\s+include\s+oral",
        ),
        entailment_overrides_contradiction=False,
        counsel_note="Confirm whether oral disclosures must be confirmed in writing within 15–30 days.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-4",
        short_description="Limited use",
        hypothesis="Receiving Party shall not use Confidential Information for any purpose other than the stated Purpose.",
        category="Confidentiality",
        entailment_cues=(
            r"for\s+no\s+purpose\s+other\s+than",
            r"solely\s+for\s+(?:the\s+|evaluating|performing|a\s+)",
            r"use\s+[^.]{0,60}?solely\s+(?:for|in\s+connection\s+with)",
            r"not\s+use\s+(?:any\s+)?(?:the\s+)?confidential\s+information\s+for\s+any\s+purpose\s+other\s+than",
            r"strictly\s+for\s+(?:evaluating|performing)",
        ),
        contradiction_cues=(
            r"may\s+use\s+confidential\s+information\s+for\s+any\s+(?:lawful|commercial|business)\s+purpose",
            r"unrestricted\s+right\s+to\s+use",
        ),
        counsel_note="Core NDA restriction limiting misuse by the Receiving Party.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-5",
        short_description="No reverse engineering",
        hypothesis="Receiving Party shall not reverse engineer, decompile, or disassemble Confidential Information.",
        category="Intellectual Property",
        entailment_cues=(
            r"shall\s+not\s+(?:copy,\s+)?reverse\s+engineer",
            r"not\s+reverse\s+engineer,\s+decompile",
            r"prohibited\s+from\s+(?:reverse\s+engineering|decompiling|disassembling)",
        ),
        contradiction_cues=(
            r"permitted\s+to\s+reverse\s+engineer",
            r"may\s+decompile\s+or\s+reverse\s+engineer",
        ),
        counsel_note="Protects software, models, and proprietary prototypes during technical due diligence.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-6",
        short_description="Sharing with third parties / representatives",
        hypothesis="Receiving Party may share Confidential Information with employees or advisors on a need-to-know basis.",
        category="Confidentiality",
        entailment_cues=(
            r"need[-\s]to[-\s]know\s+basis",
            r"disclose\s+(?:only\s+)?to\s+(?:its\s+)?(?:employees|directors|officers|advisors|representatives|affiliates)",
            r"share\s+confidential\s+information\s+with\s+(?:its\s+)?(?:representatives|employees|advisors)",
        ),
        contradiction_cues=(
            r"shall\s+not\s+disclose\s+to\s+any\s+(?:person|third\s+party)\s+whatsoever",
            r"under\s+no\s+circumstances\s+disclose\s+to\s+any\s+employee\s+or\s+advisor",
        ),
        counsel_note="Without a representatives carve-out, even internal legal counsel review is technically restricted.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-7",
        short_description="Notice on compelled disclosure",
        hypothesis="Receiving Party shall notify Disclosing Party before making a legally compelled disclosure.",
        category="Confidentiality",
        entailment_cues=(
            r"compelled\s+(?:by\s+law|to\s+disclose)[^.]{0,80}?(?:notice|notify|inform)",
            r"required\s+by\s+(?:applicable\s+)?law\s+or\s+(?:a\s+)?court\s+order.*?(?:prior\s+)?(?:written\s+)?notice",
            r"prompt\s+(?:prior\s+)?written\s+notice\s+(?:prior\s+to|of)\s+(?:such\s+)?compelled\s+disclosure",
            r"governmental\s+or\s+regulatory\s+authority.*?(?:notice|inform)",
        ),
        contradiction_cues=(
            r"without\s+(?:any\s+)?obligation\s+to\s+notify.*?compelled",
            r"may\s+comply\s+with\s+court\s+orders\s+without\s+prior\s+notice",
        ),
        entailment_overrides_contradiction=False,
        counsel_note="Allows Disclosing Party time to seek a protective order before statutory disclosure.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-8",
        short_description="Public domain exclusion",
        hypothesis="Confidential Information excludes information that enters the public domain without breach.",
        category="Confidentiality",
        entailment_cues=(
            r"publicly\s+(?:available|known)\s+(?:other\s+than|without)\s+(?:through\s+)?(?:a\s+)?breach",
            r"enters\s+the\s+public\s+domain\s+(?:through\s+no\s+fault|without\s+breach)",
            r"becomes\s+generally\s+available\s+to\s+the\s+public",
        ),
        contradiction_cues=(
            r"includes?\s+publicly\s+available\s+information",
            r"no\s+exclusion\s+for\s+public\s+domain",
        ),
        counsel_note="Standard carve-out preventing confidentiality duties over public facts.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-9",
        short_description="Prior knowledge exclusion",
        hypothesis="Confidential Information excludes information already known to the Receiving Party prior to disclosure.",
        category="Confidentiality",
        entailment_cues=(
            r"already\s+in\s+the\s+(?:lawful\s+)?possession\s+of\s+(?:the\s+)?receiving\s+party",
            r"known\s+to\s+(?:the\s+)?receiving\s+party\s+prior\s+to\s+disclosure",
            r"rightfully\s+known\s+prior\s+to",
        ),
        contradiction_cues=(
            r"even\s+if\s+previously\s+known\s+to\s+(?:the\s+)?receiving\s+party",
        ),
        counsel_note="Standard prior-knowledge carve-out protecting pre-existing internal know-how.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-10",
        short_description="Independent development exclusion",
        hypothesis="Confidential Information excludes information independently developed without use of Confidential Information.",
        category="Confidentiality",
        entailment_cues=(
            r"independently\s+developed\s+(?:by|without\s+(?:use|reference|access))",
            r"developed\s+independently\s+without\s+(?:use|reference|access)",
        ),
        contradiction_cues=(
            r"prohibits?\s+independent\s+development",
            r"residuals?\s+shall\s+not\s+apply",
        ),
        counsel_note="Essential protection for R&D teams building parallel products cleanly.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-11",
        short_description="Return or destruction of confidential information",
        hypothesis="Receiving Party shall return or destroy Confidential Information upon request or termination.",
        category="Confidentiality",
        entailment_cues=(
            r"return\s+or\s+destroy\s+(?:all\s+)?(?:documents|materials|records|confidential\s+information)",
            r"promptly\s+return\s+or\s+destroy",
            r"certify\s+(?:such\s+)?(?:return\s+or\s+)?destruction\s+in\s+writing",
        ),
        contradiction_cues=(
            r"no\s+obligation\s+to\s+return\s+or\s+destroy",
            r"may\s+retain\s+all\s+confidential\s+information\s+indefinitely",
        ),
        counsel_note="Operational check: verify automated IT backup / legal archival retention exceptions.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-12",
        short_description="No license or IP grant",
        hypothesis="The Agreement grants no license or intellectual property rights to the Receiving Party.",
        category="Intellectual Property",
        entailment_cues=(
            r"no\s+(?:licen[cs]e|right|title|interest)\s+(?:or\s+other\s+right\s+)?.*?is\s+granted",
            r"nothing\s+in\s+this\s+agreement\s+shall\s+be\s+construed\s+as\s+granting.*?licen[cs]e",
            r"remains\s+the\s+exclusive\s+property\s+of\s+(?:the\s+)?disclosing\s+party",
        ),
        contradiction_cues=(
            r"hereby\s+grants?\s+(?:a\s+)?(?:perpetual|royalty-free|worldwide)\s+licen[cs]e",
            r"transfers?\s+all\s+intellectual\s+property\s+rights",
        ),
        counsel_note="Prevents implied IP license arguments during exploratory discussions.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-13",
        short_description="Survival of obligations",
        hypothesis="Some confidentiality obligations survive expiration or termination of the Agreement.",
        category="Term and Renewal",
        entailment_cues=(
            r"obligations?\s+(?:of\s+confidentiality\s+)?shall\s+survive\s+(?:termination|expiration)",
            r"shall\s+survive\s+(?:the\s+)?(?:termination|expiry|expiration)",
            r"for\s+a\s+period\s+of\s+\d+\s+years?\s+(?:after|following)\s+(?:termination|expiration)",
        ),
        contradiction_cues=(
            r"all\s+obligations?\s+(?:under\s+this\s+agreement\s+)?shall\s+(?:cease|terminate)\s+immediately\s+upon\s+(?:expiration|termination)",
            r"no\s+obligation\s+shall\s+survive\s+termination",
        ),
        counsel_note="Ensure post-termination survival duration is finite (typically 2–5 years) except trade secrets.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-14",
        short_description="Non-solicitation of employees",
        hypothesis="Receiving Party shall not solicit or hire employees or contractors of Disclosing Party.",
        category="Non-Compete / Non-Solicit",
        entailment_cues=(
            r"shall\s+not\s+solicit,?\s*(?:hire|employ|recruit|induce)",
            r"not\s+(?:directly\s+or\s+indirectly\s+)?solicit.*?employee",
            r"non[-\s]solicitation\s+of\s+(?:employees|personnel|staff)",
        ),
        contradiction_cues=(
            r"nothing\s+herein\s+shall\s+restrict.*?soliciting\s+or\s+hiring",
            r"no\s+non[-\s]solicitation\s+restriction",
        ),
        counsel_note="In India, customer/employee non-solicit covenants must be carefully checked under Contract Act §27.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-15",
        short_description="Confidentiality of existence of Agreement",
        hypothesis="The Parties shall keep the existence and discussions of this Agreement confidential.",
        category="Confidentiality",
        entailment_cues=(
            r"existence\s+(?:and\s+terms\s+)?of\s+this\s+agreement\s+(?:shall\s+be|are)\s+confidential",
            r"not\s+disclose\s+(?:the\s+fact\s+that|that)\s+discussions\s+are\s+taking\s+place",
            r"neither\s+party\s+shall\s+issue\s+any\s+press\s+release\s+or\s+public\s+announcement",
        ),
        contradiction_cues=(
            r"either\s+party\s+may\s+publicly\s+announce\s+the\s+existence\s+of\s+this\s+agreement",
        ),
        counsel_note="Restricts unapproved PR/reference announcements of M&A or strategic talks.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-16",
        short_description="No warranty as to accuracy",
        hypothesis="Confidential Information is provided 'as is' without any representation or warranty of accuracy.",
        category="Warranty",
        entailment_cues=(
            r"provided\s+['\"]as\s+is['\"]",
            r"makes\s+no\s+(?:representation\s+or\s+)?warrant(?:y|ies)\s+(?:as\s+to\s+the\s+)?(?:accuracy|completeness)",
            r"disclaims\s+all\s+warranties.*?confidential\s+information",
        ),
        contradiction_cues=(
            r"disclosing\s+party\s+(?:expressly\s+)?warrants\s+(?:that\s+all\s+confidential\s+information\s+is\s+)?(?:accurate|complete|error-free)",
        ),
        counsel_note="Standard pre-deal disclaimer distinguishing NDA disclosures from definitive SPA warranties.",
    ),
    HypothesisSpec(
        hypothesis_id="nda-17",
        short_description="No obligation to proceed with transaction",
        hypothesis="This Agreement does not obligate either party to enter into a further business transaction.",
        category="Miscellaneous",
        entailment_cues=(
            r"no\s+obligation\s+to\s+(?:enter\s+into|proceed\s+with|consummate)\s+(?:a|any)\s+(?:transaction|further\s+agreement)",
            r"does\s+not\s+obligate\s+either\s+party\s+to\s+enter\s+into",
            r"neither\s+party\s+is\s+(?:under\s+any\s+obligation|obligated)\s+to\s+proceed",
        ),
        contradiction_cues=(
            r"parties\s+(?:hereby\s+)?commit\s+to\s+execute\s+a\s+definitive\s+agreement",
        ),
        counsel_note="Prevents treating exploratory NDA signing as a binding commitment to deal.",
    ),
)

_HYPOTHESIS_BY_ID: Dict[str, HypothesisSpec] = {h.hypothesis_id: h for h in CONTRACT_NLI_HYPOTHESES}


def looks_like_nda(title: str, clauses: Sequence[Clause], contract_type: Optional[str] = None) -> bool:
    """Return True when the document appears to be an NDA / confidentiality agreement."""
    if contract_type and contract_type.upper() == "NDA":
        return True
    header_probe = f"{title or ''} " + " ".join((c.heading or "") for c in clauses[:4])
    low = header_probe.lower()
    if any(tok in low for tok in ("non-disclosure agreement", "non disclosure agreement", "confidentiality agreement", "(nda)")):
        return True
    first_text = " ".join((c.text or "") for c in clauses[:2]).lower()[:800]
    return "non-disclosure agreement" in first_text or "confidentiality agreement" in first_text


def _locate_sentence_span(clause_text: str, match_start: int) -> Tuple[str, int, int]:
    """Return verbatim sentence ``(text, start, end)`` inside ``clause_text``."""
    raw = clause_text or ""
    before = raw[:match_start]
    start = 0
    for sep in (".", "!", "?", "\n"):
        pos = before.rfind(sep)
        if pos != -1 and pos + 1 > start:
            start = pos + 1
    end = len(raw)
    for sep in (".", "!", "?", "\n"):
        pos = raw.find(sep, match_start)
        if pos != -1 and pos < end:
            end = pos + 1
    while start < end and raw[start] in " \t\r\n":
        start += 1
    while end > start and raw[end - 1] in " \t\r\n":
        end -= 1
    return raw[start:end], start, end


def _match_patterns(
    clauses: Sequence[Clause],
    patterns: Tuple[str, ...],
) -> Optional[EvidenceSpan]:
    """Find the first matching pattern across clauses and bind verbatim EvidenceSpan."""
    for pat in patterns:
        regex = re.compile(pat, re.IGNORECASE | re.DOTALL)
        for clause in clauses:
            text = clause.text or ""
            m = regex.search(text)
            if not m:
                continue
            sent_text, start, end = _locate_sentence_span(text, m.start())
            if not sent_text:
                continue
            return EvidenceSpan(
                text=sent_text,
                char_start=start,
                char_end=end,
                clause_id=clause.clause_id,
                role="direct",
                locator="clause_text",
            )
    return None


def _evaluate_spec(spec: HypothesisSpec, clauses: Sequence[Clause]) -> dict:
    """Evaluate one ContractNLI hypothesis against segmented clauses."""
    entail_span = _match_patterns(clauses, spec.entailment_cues)
    contra_span = _match_patterns(clauses, spec.contradiction_cues) if spec.contradiction_cues else None

    if entail_span and contra_span:
        if spec.entailment_overrides_contradiction:
            label = "entailment"
            spans = [entail_span]
        else:
            label = "contradiction"
            spans = [contra_span]
        confidence = 0.85
    elif entail_span:
        label = "entailment"
        spans = [entail_span]
        confidence = 0.90
    elif contra_span:
        label = "contradiction"
        spans = [contra_span]
        confidence = 0.88
    else:
        label = "not_mentioned"
        spans = []
        confidence = 0.78

    return {
        "hypothesis_id": spec.hypothesis_id,
        "short_description": spec.short_description,
        "hypothesis": spec.hypothesis,
        "category": spec.category,
        "label": label,
        "confidence": confidence,
        "evidence_spans": spans,
        "counsel_note": spec.counsel_note,
        "method": "rule_nli",
    }


def evaluate_contract_nli(
    clauses: Sequence[Clause],
    *,
    hypothesis_ids: Optional[Sequence[str]] = None,
) -> List[dict]:
    """Run all (or selected) ContractNLI hypotheses across segmented contract clauses."""
    selected = (
        [_HYPOTHESIS_BY_ID[hid] for hid in hypothesis_ids if hid in _HYPOTHESIS_BY_ID]
        if hypothesis_ids
        else list(CONTRACT_NLI_HYPOTHESES)
    )
    return [_evaluate_spec(spec, clauses) for spec in selected]


def evaluate_hypothesis_on_text(text: str, hypothesis_id: str) -> dict:
    """Evaluate a single ContractNLI hypothesis against raw contract text."""
    spec = _HYPOTHESIS_BY_ID.get(hypothesis_id)
    if spec is None:
        raise KeyError(f"Unknown ContractNLI hypothesis_id: {hypothesis_id!r}")
    clause = Clause(
        clause_id="doc_0",
        text=text or "",
        char_start=0,
        char_end=len(text or ""),
    )
    return _evaluate_spec(spec, [clause])
