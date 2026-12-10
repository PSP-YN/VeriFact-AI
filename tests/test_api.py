from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.evaluation import evaluate_verdicts

client = TestClient(app)


def test_health_endpoint_and_security_headers():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "VeriFact AI"
    assert response.json()["version"] == "1.0.0"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_verify_endpoint_with_mocked_external_services(monkeypatch):
    async def fake_search(claim, max_results=5):
        return [{"evidence_id": "E1", "domain": "example.org", "title": "Example source",
                 "url": "https://example.org", "snippet": "Evidence text", "retrieved_at": "test"}]

    async def fake_assess(claim, evidence):
        return {
            "verdict": "supported", "rationale": "Mocked unit-test assessment",
            "evidence_assessments": [{"evidence_id": "E1", "relation": "supports", "explanation": "Direct match"}],
            "evidence_mapping_status": "mapped",
            "freshness_score": 90, "freshness_score_status": "model_assessment_uncalibrated",
            "confidence": 0.8, "confidence_status": "model_estimate_uncalibrated",
            "model": "test-model",
        }

    monkeypatch.setattr("app.main.search_evidence", fake_search)
    monkeypatch.setattr("app.main.assess_claim", fake_assess)
    response = client.post("/api/v1/verify", json={"answer": "The latest version is v2."})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    payload = response.json()
    assert payload["claim_count"] == 1
    assert payload["claims"][0]["verdict"] == "supported"
    assert payload["claims"][0]["assessment_status"] == "assessed"
    assert payload["claims"][0]["evidence_assessments"][0]["evidence_id"] == "E1"
    assert payload["claims"][0]["source_coverage"]["independent_domain_count"] == 1
    assert payload["verification_status"] == "model_assessed"
    assert payload["claims"][0]["freshness_score"] == 90


def test_verify_rejects_more_than_twelve_claims():
    answer = " ".join(f"Claim {index}." for index in range(13))
    response = client.post("/api/v1/verify", json={"answer": answer})
    assert response.status_code == 413


def test_failed_bifrost_assessment_is_not_counted_as_assessed(monkeypatch):
    async def fake_search(claim, max_results=5):
        return []

    async def failed_assess(claim, evidence):
        from app.verifier import BifrostVerificationError
        raise BifrostVerificationError("simulated bad response")

    monkeypatch.setattr("app.main.search_evidence", fake_search)
    monkeypatch.setattr("app.main.assess_claim", failed_assess)
    response = client.post("/api/v1/verify", json={"answer": "The latest version is v2."})
    assert response.status_code == 200
    payload = response.json()
    assert payload["verification_status"] == "evidence_only"
    assert payload["assessed_claim_count"] == 0
    assert payload["claims"][0]["verdict"] == "inconclusive"
    assert payload["claims"][0]["assessment_status"] == "failed"
    assert payload["claims"][0]["review_required"] is True


def test_partial_assessment_is_reported_explicitly(monkeypatch):
    async def fake_search(claim, max_results=5):
        return []

    calls = 0
    async def mixed_assess(claim, evidence):
        nonlocal calls
        calls += 1
        if calls == 2:
            from app.verifier import BifrostVerificationError
            raise BifrostVerificationError("simulated provider timeout")
        return {
            "verdict": "supported", "rationale": "Test assessment",
            "evidence_assessments": [], "evidence_mapping_status": "no_evidence_mapping",
            "freshness_score": 80, "freshness_score_status": "model_assessment_uncalibrated",
            "confidence": 0.7, "confidence_status": "model_estimate_uncalibrated",
            "model": "test-model",
        }

    monkeypatch.setattr("app.main.search_evidence", fake_search)
    monkeypatch.setattr("app.main.assess_claim", mixed_assess)
    response = client.post("/api/v1/verify", json={"answer": "Claim one is current. Claim two is also current."})
    assert response.status_code == 200
    payload = response.json()
    assert payload["verification_status"] == "partially_assessed"
    assert payload["assessed_claim_count"] == 1
    assert [claim["assessment_status"] for claim in payload["claims"]] == ["assessed", "failed"]


def test_evaluation_metrics_and_freshness_mae():
    metrics = evaluate_verdicts(
        ["supported", "contradicted", "inconclusive"],
        ["supported", "supported", "inconclusive"],
        expected_freshness=[80, None, 40],
        predicted_freshness=[70, 90, 40],
    )
    assert metrics["sample_count"] == 3
    assert metrics["accuracy"] == pytest.approx(2 / 3, abs=0.0001)
    assert metrics["coverage"] == pytest.approx(2 / 3, abs=0.0001)
    assert metrics["freshness_mae"] == 5
    assert metrics["freshness_mae_sample_count"] == 2


def test_evaluation_rejects_mismatched_and_empty_data():
    with pytest.raises(ValueError):
        evaluate_verdicts(["supported"], ["supported", "contradicted"])
    with pytest.raises(ValueError):
        evaluate_verdicts([], [])


def test_verify_bounds_concurrency_and_preserves_claim_order(monkeypatch):
    import asyncio

    async def fake_extract(answer):
        return ([f"claim {i}" for i in range(1, 8)], "model_atomic")

    active = 0
    peak = 0

    async def fake_search(claim, max_results=5):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        return []

    async def fake_assess(claim, evidence):
        return {
            "verdict": "inconclusive", "rationale": "test", "evidence_assessments": [],
            "evidence_mapping_status": "no_evidence_mapping", "freshness_score": None,
            "freshness_score_status": "not_assessed", "confidence": None,
            "confidence_status": "not_assessed", "model": "test-model",
        }

    monkeypatch.setattr("app.main.extract_atomic_claims", fake_extract)
    monkeypatch.setattr("app.main.search_evidence", fake_search)
    monkeypatch.setattr("app.main.assess_claim", fake_assess)
    response = client.post("/api/v1/verify", json={"answer": "multi claim answer"})
    assert response.status_code == 200
    payload = response.json()
    assert [item["claim"] for item in payload["claims"]] == [f"claim {i}" for i in range(1, 8)]
    assert peak <= 3
    assert payload["assessed_claim_count"] == 7
