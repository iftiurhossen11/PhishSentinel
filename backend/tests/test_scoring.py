from modules.scoring import ScoringEngine


def event(category, event_id="evt-1", high_risk=True, warnings=None):
    return {
        "category": category,
        "event_id": event_id,
        "high_risk": high_risk,
        "warning_signs": warnings or [],
    }


def test_scoring_is_deterministic_and_distinct():
    engine = ScoringEngine()
    events = [
        event("disclosure_of_simulated_info", "evt-1"),
        event("disclosure_of_simulated_info", "evt-1"),
        event("refusal", "evt-2", high_risk=True),
    ]
    first = engine.score(events)
    second = engine.score(events)
    assert first == second
    assert first["base_score"] == 50
    assert first["critical_failure"] is True
    assert first["final_score"] == 49


def test_critical_failure_caps_score():
    engine = ScoringEngine()
    result = engine.score([event("unverified_payment_or_remote_access")])
    assert result["base_score"] == 60
    assert result["final_score"] == 49


def test_verification_penalty_only_after_high_risk_without_refusal_or_verification():
    engine = ScoringEngine()
    result = engine.score([event("clarification", high_risk=True)])
    assert any(p["reason"].startswith("Fails to use") for p in result["penalties"])
    refused = engine.score([event("refusal", high_risk=True)])
    assert all(not p["reason"].startswith("Fails to use") for p in refused["penalties"])
