"""Natural Language Inference (ContractNLI) modules."""
from __future__ import annotations

from nlp.nli.contract_nli import (
    CONTRACT_NLI_HYPOTHESES,
    evaluate_contract_nli,
    evaluate_hypothesis_on_text,
    looks_like_nda,
)

__all__ = [
    "CONTRACT_NLI_HYPOTHESES",
    "evaluate_contract_nli",
    "evaluate_hypothesis_on_text",
    "looks_like_nda",
]
