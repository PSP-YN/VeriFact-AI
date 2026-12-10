import asyncio
import pytest

from app.verifier import BifrostVerificationError, _parse_json, assess_claim


def test_parse_json_plain():
    assert _parse_json('{"verdict":"supported"}')["verdict"] == "supported"


def test_parse_json_rejects_invalid():
    with pytest.raises(BifrostVerificationError):
        _parse_json("not json")


def test_assess_claim_returns_none_when_gateway_unconfigured(monkeypatch):
    monkeypatch.delenv("BIFROST_BASE_URL", raising=False)
    monkeypatch.delenv("BIFROST_MODEL", raising=False)
    assert asyncio.run(assess_claim("claim", [])) is None


def _mock_gateway(monkeypatch, content):
    class Response:
        def raise_for_status(self): return None
        def json(self):
            return {"choices": [{"message": {"content": content}}]}

    class Client:
        def __init__(self, *args, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
        async def post(self, *args, **kwargs): return Response()

    monkeypatch.setenv("BIFROST_BASE_URL", "http://bifrost.local")
    monkeypatch.setenv("BIFROST_MODEL", "test/model")
    monkeypatch.setattr("app.verifier.httpx.AsyncClient", Client)


def test_assess_claim_maps_evidence_and_keeps_supported_verdict(monkeypatch):
    _mock_gateway(monkeypatch, '{"verdict":"supported","rationale":"Direct match.",'
        '"evidence_assessments":[{"evidence_id":"E1","relation":"supports","explanation":"Official notice"}],'
        '"freshness_score":90,"confidence":0.8}')
    result = asyncio.run(assess_claim("claim", [{"evidence_id":"E1","snippet":"Supports"}]))
    assert result["verdict"] == "supported"
    assert result["evidence_mapping_status"] == "mapped"
    assert result["evidence_assessments"][0]["evidence_id"] == "E1"


def test_assess_claim_downgrades_unmapped_supported_verdict(monkeypatch):
    _mock_gateway(monkeypatch, '{"verdict":"supported","rationale":"Looks right.",'
        '"evidence_assessments":[],"freshness_score":80,"confidence":0.9}')
    result = asyncio.run(assess_claim("claim", [{"evidence_id":"E1"}]))
    assert result["verdict"] == "inconclusive"
    assert result["evidence_mapping_status"] == "no_evidence_mapping"


def test_assess_claim_ignores_unknown_evidence_ids(monkeypatch):
    _mock_gateway(monkeypatch, '{"verdict":"contradicted","rationale":"No valid mapping.",'
        '"evidence_assessments":[{"evidence_id":"E99","relation":"contradicts"}]}')
    result = asyncio.run(assess_claim("claim", [{"evidence_id":"E1"}]))
    assert result["verdict"] == "inconclusive"
    assert result["evidence_assessments"] == []


@pytest.mark.parametrize("payload", [
    '{"verdict":"supported","evidence_assessments":[],"freshness_score":true}',
    '{"verdict":"supported","evidence_assessments":[],"confidence":NaN}',
    '{"verdict":[],"evidence_assessments":[]}',
])
def test_assess_claim_rejects_invalid_fields(monkeypatch, payload):
    _mock_gateway(monkeypatch, payload)
    with pytest.raises(BifrostVerificationError):
        asyncio.run(assess_claim("claim", []))
