"""Request / response schemas for the BharatContract AI API."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.time import utcnow

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class ContractType(str, Enum):
    MSA = "MSA"
    NDA = "NDA"
    SPA = "SPA"
    EMPLOYMENT = "Employment"
    VENDOR = "Vendor"
    LEASE = "Lease"
    SERVICE = "Service"
    OTHER = "Other"


class PartySide(str, Enum):
    PROVIDER = "Provider"
    CUSTOMER = "Customer"
    EMPLOYER = "Employer"
    EMPLOYEE = "Employee"
    VENDOR = "Vendor"
    BUYER = "Buyer"
    SELLER = "Seller"
    NEUTRAL = "Neutral"


class RiskSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ObligationType(str, Enum):
    OBLIGATION = "obligation"
    RIGHT = "right"
    PROHIBITION = "prohibition"
    CONDITION = "condition"


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class UserRole(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------


class Entity(BaseModel):
    text: str
    label: str
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    confidence: float = 1.0
    source: str = "regex"  # 'ner' | 'regex' | 'rule'


class Clause(BaseModel):
    clause_id: str
    section_number: Optional[str] = None
    heading: Optional[str] = None
    text: str
    page_hint: Optional[int] = None
    char_start: int = 0
    char_end: int = 0
    clause_types: List[str] = Field(default_factory=list)
    risk_score: float = 0.0
    risk_level: RiskSeverity = RiskSeverity.LOW
    risk_reasons: List[str] = Field(default_factory=list)
    entities: List[Entity] = Field(default_factory=list)
    # P1: deterministic cross-reference / context bundle (additive, optional).
    context: Optional[Dict[str, Any]] = None


class Obligation(BaseModel):
    obligation_id: str
    clause_id: str
    text: str
    obligation_type: ObligationType = ObligationType.OBLIGATION
    subject: Optional[str] = None
    counterparty: Optional[str] = None
    action: Optional[str] = None
    object: Optional[str] = None
    condition: Optional[str] = None
    deadline_expression: Optional[str] = None
    deadline_date: Optional[str] = None
    # Recurring performance cadence ("monthly", "quarterly", ...) extracted
    # from a frequency adverb in the obligation sentence. ``None`` (the common
    # case) means no recurring cadence is stated.
    frequency: Optional[str] = None
    risk_level: RiskSeverity = RiskSeverity.LOW
    confidence: float = 0.7
    source: str = "rule"
    # Zero-based, end-exclusive offsets into the clause text passed to the
    # extractor (the same string stored as ``Clause.text``). ``text`` above is
    # the exact source substring when offsets are present. Both are None when
    # the sentence cannot be located unambiguously (e.g. repeated sentences).
    char_start: Optional[int] = None
    char_end: Optional[int] = None


class CaseLawReference(BaseModel):
    """A non-authoritative pointer to the statute/case behind a risk rule."""

    citation: str
    summary: str
    jurisdiction: str = "India"
    # Verification metadata (charter §9.2). ``verified_on`` is an ISO date the
    # citation was checked against a primary source; ``None`` (the default for
    # all curated entries) means it has not been independently verified.
    # ``verify_note`` carries the honest state in a machine-readable form.
    verified_on: Optional[str] = None
    verify_note: Optional[str] = None


class EvidenceSpan(BaseModel):
    """A passage supporting a finding.

    ``locator="clause_text"`` means ``char_start``/``char_end`` are offsets into the
    *clause text as stored in ``Clause.text``* (cleaned/segmented text), NOT raw file
    bytes. Offsets are therefore only meaningful together with ``clause_id``.
    """

    text: str
    char_start: int
    char_end: int
    clause_id: Optional[str] = None
    role: str = "direct"  # "direct" | "contextual"
    locator: str = "clause_text"


class RiskFlag(BaseModel):
    risk_id: str
    clause_id: Optional[str] = None
    rule_id: str
    name: str
    severity: RiskSeverity
    explanation: str
    recommendation: Optional[str] = None
    score: float = 0.0
    case_law: List[CaseLawReference] = Field(default_factory=list)
    # P2: evidence binding (additive; defaults keep older payloads valid).
    source: str = "rule"  # "rule" | "model"
    evidence_status: str = "unavailable"  # direct | contextual | unverified | unavailable
    evidence_spans: List[EvidenceSpan] = Field(default_factory=list)
    search_scope: Optional[str] = None
    related_clause_ids: List[str] = Field(default_factory=list)
    # P4: advisory cross-reference analysis (additive; never suppresses a finding).
    cross_reference_note: Optional[str] = None
    # P2 (C7): the exact trigger phrase / matched span that fired the rule.
    # Used by ``_bind_evidence`` to bind a tight evidence span rather than the
    # whole clause. ``None`` for contract-level or trigger-less findings.
    evidence_text: Optional[str] = None
    # P5 (charter §5.A): why-it-matters enrichment. All fields are populated
    # only when the rule logic genuinely knows the answer from the available
    # data; every field is left ``None`` when it cannot be determined
    # (never fabricated). Older payloads without these keys still validate.
    # One sentence on the practical consequence if the clause operates as
    # written.
    impact_summary: Optional[str] = None
    # Which parties are affected — by name when the name is known from
    # ``ContractSummary.parties``, else a role ("both parties").
    affected_parties: Optional[List[str]] = None
    # A concrete suggested next review step for a human reviewer.
    review_action: Optional[str] = None
    # What remains uncertain after the automated check (the residual
    # manual-review burden, e.g. "phrase-based search; the protection may be
    # expressed differently or located in an annex").
    uncertainty_note: Optional[str] = None


class ContractSummary(BaseModel):
    contract_id: str
    title: str
    file_name: str
    contract_type: ContractType = ContractType.OTHER
    jurisdiction: str = "India"
    parties: List[str] = Field(default_factory=list)
    effective_date: Optional[str] = None
    expiry_date: Optional[str] = None
    governing_law: Optional[str] = None
    arbitration_seat: Optional[str] = None
    stamp_duty_mentioned: bool = False
    tds_mentioned: bool = False
    gstin_mentioned: bool = False
    overall_risk_score: float = 0.0
    overall_risk_level: RiskSeverity = RiskSeverity.LOW
    high_risk_clauses: int = 0
    missing_clauses: List[str] = Field(default_factory=list)
    # P5 (charter: score explainability): per-term contributions of
    # ``overall_risk_score`` so a reviewer can see WHY the score is what it is
    # (top finding, volume, severity mass — see ``nlp.risk_scoring.scorer``).
    # Numeric keys: "top", "volume", "severity_mass", "cap_adjustment".
    # The ``findings_by_severity`` entry maps a severity label to its count
    # (int), hence the ``Any`` leaf type.
    risk_score_breakdown: Optional[Dict[str, Any]] = None
    # P5: one-line honesty note attached to the score. Always set by the
    # analyzer; never a probability or a legal assessment.
    score_caveat: Optional[str] = None
    top_risks: List[RiskFlag] = Field(default_factory=list)
    clause_count: int = 0
    obligation_count: int = 0
    analyzed_at: datetime = Field(default_factory=utcnow)


class NLIHypothesisVerdict(BaseModel):
    """Document-level NLI evaluation of one ContractNLI NDA hypothesis."""

    hypothesis_id: str
    short_description: str
    hypothesis: str
    category: str
    label: str  # "entailment" | "contradiction" | "not_mentioned"
    confidence: float = 0.75
    evidence_spans: List[EvidenceSpan] = Field(default_factory=list)
    counsel_note: str = ""
    method: str = "rule_nli"


class AnalysisResult(BaseModel):
    contract: ContractSummary
    clauses: List[Clause] = Field(default_factory=list)
    obligations: List[Obligation] = Field(default_factory=list)
    risks: List[RiskFlag] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    nda_nli: Optional[List[NLIHypothesisVerdict]] = None


class JobInfo(BaseModel):
    job_id: str
    contract_id: str
    owner: str = ""
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    message: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)
    finished_at: Optional[datetime] = None
    result: Optional[AnalysisResult] = None
    error: Optional[str] = None
    # Set when a SUCCEEDED job's stored result JSON could not be re-validated
    # (schema drift / corruption). ``result`` is None in that case.
    result_error: Optional[str] = None


# ---------------------------------------------------------------------------
# Request payloads
# ---------------------------------------------------------------------------


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str
    role: str


class UserInfo(BaseModel):
    username: str
    role: str
    authenticated: bool = False


class ContractMetadata(BaseModel):
    contract_type: ContractType = ContractType.OTHER
    user_role: PartySide = PartySide.CUSTOMER
    jurisdiction: str = "India"
    playbook_id: Optional[str] = None


class GraphNode(BaseModel):
    id: str
    label: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphSnapshot(BaseModel):
    contract_id: str
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class ContractNLICheckResponse(BaseModel):
    contract_id: str
    hypotheses: List[NLIHypothesisVerdict] = Field(default_factory=list)


class SampleCategorySummary(BaseModel):
    category: str
    count: int
    description: str = ""


class SampleContractSummary(BaseModel):
    sample_id: str
    title: str
    category: str
    index: int
    party_1: str = ""
    party_2: str = ""
    effective_date: str = ""
    city: str = ""
    state: str = ""
    has_uncapped_liability: bool = False
    auto_renew: bool = False
    arbitration_seat: str = ""
    arbitration_venue: str = ""
    governing_law: str = ""
    clause_count: int = 0
    file_name: str


class SampleContractDetail(SampleContractSummary):
    content: str


class SampleContractListResponse(BaseModel):
    total: int
    categories: List[SampleCategorySummary] = Field(default_factory=list)
    samples: List[SampleContractSummary] = Field(default_factory=list)


class SampleAnalyzeRequest(BaseModel):
    user_role: PartySide = PartySide.CUSTOMER
    jurisdiction: str = "India"
