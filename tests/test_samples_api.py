"""Tests for the synthetic contract corpus API endpoints."""
from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_list_synthetic_samples_returns_all_categories():
    res = client.get("/api/v1/contracts/samples")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 240
    assert len(body["samples"]) == 240
    categories = {c["category"]: c["count"] for c in body["categories"]}
    assert categories == {
        "MSA": 30,
        "NDA": 30,
        "Employment": 30,
        "Vendor": 30,
        "Lease": 30,
        "Service": 30,
        "SPA": 30,
        "Consulting": 30,
    }


def test_list_synthetic_samples_filters_category_and_search():
    res = client.get("/api/v1/contracts/samples", params={"category": "NDA", "limit": 10})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 30
    assert len(body["samples"]) == 10
    assert all(s["category"] == "NDA" for s in body["samples"])

    # Unknown sample id / traversal attempt returns 404
    missing = client.get("/api/v1/contracts/samples/..%2F..%2Fsecrets")
    assert missing.status_code == 404


def test_get_sample_detail_and_analyze_roundtrip():
    detail = client.get("/api/v1/contracts/samples/nda_01")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["sample_id"] == "nda_01"
    assert len(detail_body["content"]) > 200

    job_res = client.post(
        "/api/v1/contracts/samples/nda_01/analyze",
        json={"user_role": "Customer", "jurisdiction": "India"},
    )
    assert job_res.status_code == 200
    job = job_res.json()
    assert job["contract_id"]

    deadline = time.time() + 20.0
    status = job["status"]
    while status in {"queued", "running"} and time.time() < deadline:
        time.sleep(0.25)
        polled = client.get(f"/api/v1/jobs/{job['job_id']}").json()
        status = polled["status"]
    assert status == "succeeded"

    nda = client.get(f"/api/v1/contracts/{job['contract_id']}/nda-check")
    assert nda.status_code == 200
    assert len(nda.json()["hypotheses"]) == 17
