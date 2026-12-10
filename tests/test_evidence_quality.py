from app.verify import classify_source_authority, safe_source_url, source_coverage, temporal_sensitivity


def test_source_authority_does_not_trust_lookalike_domains():
    assert classify_source_authority("https://nodejs.org.evil.example/path") == "unclassified"
    assert classify_source_authority("https://nodejs.org/path") == "known_primary_source"


def test_safe_source_url_rejects_credentials_and_non_http():
    assert safe_source_url("javascript:alert(1)") is None
    assert safe_source_url("https://user:pass@example.com/path") is None
    assert safe_source_url("https://example.com/path#fragment") == "https://example.com/path"


def test_source_coverage_counts_distinct_domains():
    result = source_coverage([{"domain":"a.example"},{"domain":"a.example"},{"domain":"b.example"}])
    assert result["evidence_count"] == 3
    assert result["independent_domain_count"] == 2
    assert result["has_multiple_domains"] is True


def test_temporal_sensitivity_is_a_triage_hint():
    assert temporal_sensitivity("The latest version is 4.2") == "time_sensitive"
    assert temporal_sensitivity("Water is composed of hydrogen and oxygen") == "not_obviously_time_sensitive"
