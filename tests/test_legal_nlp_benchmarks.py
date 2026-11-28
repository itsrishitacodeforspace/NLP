"""Tests for ContractNLI, LegalBench, OpenNyAI NER, and InLegalBERT integration."""
from __future__ import annotations

import json
from pathlib import Path

from app.core.config import get_settings
from app.models.schemas import Clause, ContractSummary, ContractType, PartySide
from app.services.analyzer import analyse_bytes
from nlp.clause_classification.classifier_ml import classify_with_transformer
from nlp.datasets.contract_nli import iter_examples as iter_cnli_examples
from nlp.datasets.contract_nli import load_documents
from nlp.datasets.legalbench import load_tsv_task
from nlp.evaluation.benchmarks import run_all_benchmarks
from nlp.ner.indian_legal_ner import extract_indian_legal_entities, normalize_legal_provisions
from nlp.ner.ner import extract_entities
from nlp.ner.ner_ml import enrich_entities_with_opennyai, map_opennyai_entities
from nlp.nli.contract_nli import CONTRACT_NLI_HYPOTHESES, evaluate_contract_nli
from nlp.risk_scoring.rules import RISK_RULES, apply_rules
from nlp.taxonomy import map_contractnli_label, map_legalbench_task


def test_config_defaults_use_indian_legal_backbones():
    settings = get_settings()
    assert settings.clause_model == "law-ai/InLegalBERT"
    assert settings.opennyai_ner_model == "en_legal_ner_trf"
    assert settings.enable_ml_encoder is False
    assert settings.enable_opennyai_ner is False
    assert settings.enable_contract_nli is True


def test_ml_adapters_degrade_gracefully_when_disabled():
    assert classify_with_transformer("Payment is due within 30 days.") is None
    kept = enrich_entities_with_opennyai(
        "Section 27 of the Indian Contract Act, 1872.",
        existing=[],
    )
    assert kept == []


def test_opennyai_label_mapping():
    mapped = map_opennyai_entities(
        [
            {"text": "Supreme Court of India", "label": "COURT", "start_char": 0, "end_char": 22},
            {"text": "Indian Contract Act, 1872", "label": "STATUTE", "start_char": 26, "end_char": 51},
            {"text": "Section 27", "label": "PROVISION", "start_char": 55, "end_char": 65},
            {"text": "XYZ Ltd", "label": "PETITIONER", "start_char": 70, "end_char": 77},
            {"text": "Mumbai", "label": "GPE", "start_char": 80, "end_char": 86},
            {"text": "ignored", "label": "UNKNOWN_LABEL", "start_char": 0, "end_char": 7},
        ]
    )
    assert [(e.label, e.text) for e in mapped] == [
        ("COURT", "Supreme Court of India"),
        ("STATUTE", "Indian Contract Act, 1872"),
        ("PROVISION", "Section 27"),
        ("PARTY", "XYZ Ltd"),
        ("JURISDICTION_CITY", "Mumbai"),
    ]
    assert all(e.source == "opennyai" for e in mapped)


def test_indian_legal_ner_statute_provision_court_precedent_and_offsets():
    text = (
        "Under Section 27 of the Indian Contract Act, 1872, non-compete covenants after termination "
        "may be void before the Delhi High Court. See Bharat Aluminium Co. v. Kaiser Aluminium, "
        "(2012) 9 SCC 552 and Section 194J of the Income-tax Act, 1961."
    )
    entities = extract_indian_legal_entities(text)
    labels = {(e.label, e.text) for e in entities}
    assert ("STATUTE", "Indian Contract Act, 1872") in labels
    assert ("STATUTE", "Income-tax Act, 1961") in labels
    assert ("COURT", "Delhi High Court") in labels
    assert any(lbl == "PROVISION" and "Section 27" in val for lbl, val in labels)
    assert any(lbl == "PROVISION" and "Section 194J" in val for lbl, val in labels)
    assert any(lbl == "PRECEDENT" and "9 SCC 552" in val for lbl, val in labels)

    # Strict offset integrity: every entity slices raw input text identically.
    for ent in entities:
        assert text[ent.start_char : ent.end_char] == ent.text

    # Internal contract cross-references must not be mislabeled as statutory PROVISIONs.
    clause_ref_ents = extract_indian_legal_entities("Liability is limited as set out in Section 7.4 of this Agreement.")
    assert not any(e.label == "PROVISION" for e in clause_ref_ents)

    # Provision -> Statute normalization link
    links = normalize_legal_provisions(text)
    assert any(lk["statute"] == "Indian Contract Act, 1872" for lk in links)

    # Integrated extract_entities includes statutory entities too.
    full = extract_entities(text, clause_text=text)
    assert any(e.label == "STATUTE" for e in full.entities)


def test_contract_nli_17_hypotheses_and_evidence_grounding():
    assert len(CONTRACT_NLI_HYPOTHESES) == 17
    clauses = [
        Clause(
            clause_id="c1",
            text=(
                "Confidential Information includes information disclosed orally or in writing, "
                "whether or not marked as confidential. Receiving Party shall use Confidential "
                "Information solely for the purpose of evaluating a transaction."
            ),
        ),
        Clause(
            clause_id="c2",
            text=(
                "Confidential Information excludes information that enters the public domain without breach, "
                "or is independently developed without access. Receiving Party shall notify Disclosing Party "
                "with prompt prior written notice prior to compelled disclosure. Confidentiality obligations "
                "shall survive termination of this Agreement for three years."
            ),
        ),
    ]
    verdicts = {v["hypothesis_id"]: v for v in evaluate_contract_nli(clauses)}
    assert verdicts["nda-1"]["label"] == "contradiction"
    assert verdicts["nda-3"]["label"] == "entailment"
    assert verdicts["nda-4"]["label"] == "entailment"
    assert verdicts["nda-7"]["label"] == "entailment"
    assert verdicts["nda-8"]["label"] == "entailment"
    assert verdicts["nda-10"]["label"] == "entailment"
    assert verdicts["nda-13"]["label"] == "entailment"
    assert verdicts["nda-5"]["label"] == "not_mentioned"
    assert verdicts["nda-5"]["evidence_spans"] == []

    by_id = {c.clause_id: c.text for c in clauses}
    for v in verdicts.values():
        if v["label"] in {"entailment", "contradiction"}:
            assert v["evidence_spans"], f"missing evidence for {v['hypothesis_id']}"
            for sp in v["evidence_spans"]:
                assert by_id[sp.clause_id][sp.char_start : sp.char_end] == sp.text


def test_unfair_modification_rule_legalbench_and_nda_carveout_rule():
    bad_clause = Clause(
        clause_id="c_mod",
        text="Vendor reserves the right to modify these terms at any time in its sole discretion without prior notice.",
    )
    good_clause = Clause(
        clause_id="c_ok",
        text="This Agreement may only be amended by mutual written agreement signed by both parties.",
    )
    summary = ContractSummary(contract_id="t1", title="SaaS Terms", file_name="tos.txt")

    flags_bad = apply_rules([bad_clause], summary)
    assert any(f.rule_id == "RISK_UNFAIR_MOD_001" for f in flags_bad)
    mod_flag = next(f for f in flags_bad if f.rule_id == "RISK_UNFAIR_MOD_001")
    assert mod_flag.evidence_status == "direct"
    assert mod_flag.evidence_spans and mod_flag.evidence_spans[0].text in bad_clause.text

    flags_good = apply_rules([good_clause], summary)
    assert not any(f.rule_id == "RISK_UNFAIR_MOD_001" for f in flags_good)

    # Full NDA pipeline populates nda_nli & detects missing carve-outs when absent
    nda_missing_carveouts = (
        "NON-DISCLOSURE AGREEMENT\n\n"
        "1. Confidentiality\n"
        "Receiving Party shall hold all Confidential Information in strict confidence.\n"
    ).encode("utf-8")
    res_missing = analyse_bytes(
        nda_missing_carveouts,
        "nda_incomplete.txt",
        contract_id="nda_inc",
        contract_type=ContractType.NDA,
        user_role=PartySide.NEUTRAL,
    )
    assert res_missing.nda_nli is not None and len(res_missing.nda_nli) == 17
    assert any(f.rule_id == "RISK_NDA_001" for f in res_missing.risks)

    # Verify RISK_NDA_001 is registered in RISK_RULES for gold validation compatibility.
    assert any(r.rule_id == "RISK_NDA_001" for r in RISK_RULES)
    assert any(r.rule_id == "RISK_UNFAIR_MOD_001" for r in RISK_RULES)


def test_contractnli_and_legalbench_loaders_and_taxonomy(tmp_path: Path):
    assert map_contractnli_label("nda-13") == "Term and Renewal"
    assert map_legalbench_task("unfair_tos", "Unilateral change") == "Change Control"
    assert map_legalbench_task("cuad_governing_law", "Yes") == "Governing Law"

    # Mock Stanford ContractNLI JSON split
    doc_text = "Confidential Information excludes information entering the public domain without breach."
    cnli_file = tmp_path / "test.json"
    cnli_file.write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "id": 42,
                        "file_name": "sample_nda.pdf",
                        "text": doc_text,
                        "spans": [[0, len(doc_text)]],
                        "annotation_sets": [
                            {
                                "annotations": {
                                    "nda-8": {"choice": "Entailment", "spans": [0]},
                                    "nda-5": {"choice": "NotMentioned", "spans": []},
                                }
                            }
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    docs = load_documents(cnli_file)
    assert len(docs) == 1 and docs[0].split == "test"
    examples = list(iter_cnli_examples(cnli_file))
    assert len(examples) == 1 and examples[0].category == "Confidentiality"

    # Mock LegalBench TSV task
    lb_dir = tmp_path / "unfair_tos"
    lb_dir.mkdir()
    tsv = lb_dir / "test.tsv"
    tsv.write_text(
        "index\ttext\tanswer\n"
        "0\tWe may modify terms without notice.\tUnilateral change\n",
        encoding="utf-8",
    )
    rows = load_tsv_task(tsv)
    assert len(rows) == 1
    assert rows[0].task == "unfair_tos"
    assert rows[0].clause_type_hint == "Change Control"


def test_multi_benchmark_harness_offline():
    report = run_all_benchmarks()
    assert report["contract_nli"]["accuracy"] >= 0.80
    assert report["contract_nli"]["evidence_offset_integrity"] is True
    assert report["legalbench"]["accuracy"] >= 0.80
    assert report["opennyai_ner"]["f1"] >= 0.85
    assert report["opennyai_ner"]["offset_integrity"] is True


def test_api_nda_check_endpoint(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.services.jobs import create_job, update_job

    text = (
        "MUTUAL NON-DISCLOSURE AGREEMENT\n\n"
        "1. Confidentiality\nReceiving Party shall use Confidential Information solely for evaluating "
        "a partnership and shall survive termination for two years.\n"
    ).encode("utf-8")
    res = analyse_bytes(
        text,
        "test_nda.txt",
        contract_id="c_nda_api_test",
        contract_type=ContractType.NDA,
    )
    job = create_job("c_nda_api_test")
    from app.models.schemas import JobStatus

    update_job(job.job_id, status=JobStatus.SUCCEEDED, progress=1.0, result=res)

    client = TestClient(app)
    resp = client.get("/api/v1/contracts/c_nda_api_test/nda-check")
    assert resp.status_code == 200
    body = resp.json()
    assert body["contract_id"] == "c_nda_api_test"
    assert len(body["hypotheses"]) == 17
    hyp_map = {h["hypothesis_id"]: h for h in body["hypotheses"]}
    assert hyp_map["nda-4"]["label"] == "entailment"
    assert hyp_map["nda-13"]["label"] == "entailment"
