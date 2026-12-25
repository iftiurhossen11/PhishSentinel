import os
import sys
import tempfile
from pathlib import Path

TEST_TEMP_DIR = tempfile.TemporaryDirectory(prefix="phishsentinel-tests-")
os.environ["PHISH_DB_PATH"] = str(Path(TEST_TEMP_DIR.name) / "test.db")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app, engine, evaluator, mask_sensitive_input


def headers(client):
    response = client.get("/api/csrf")
    return {"X-CSRF-Token": response.get_json()["csrf_token"]}


def test_uncertain_threshold_is_incomplete():
    client = app.test_client()
    csrf = headers(client)
    start = client.post(
        "/api/session/start",
        json={"scenario_id": "bank", "difficulty": "Basic"},
        headers=csrf,
    )
    assert start.status_code == 200
    session_id = start.get_json()["session_id"]

    for text in (
        "random gibberish",
        "random gibberish",
        "I will verify using the official number",
        "I will verify using the official number",
        "I will verify using the official number",
    ):
        response = client.post(
            "/api/session/respond",
            json={"session_id": session_id, "response": text},
            headers=csrf,
        )
        assert response.status_code == 200
    assert response.get_json()["terminal"] is True
    assert response.get_json()["incomplete"] is True

    report = client.get(f"/api/session/{session_id}/report")
    assert report.status_code == 200
    assert report.get_json()["band"] is None
    assert report.get_json()["score"]["final_score"] is None


def test_terminal_prompt_is_displayed_and_requires_a_response():
    client = app.test_client()
    csrf = headers(client)
    start = client.post(
        "/api/session/start",
        json={"scenario_id": "bank", "difficulty": "Basic"},
        headers=csrf,
    )
    session_id = start.get_json()["session_id"]

    for _ in range(4):
        response = client.post(
            "/api/session/respond",
            json={
                "session_id": session_id,
                "response": "I will verify using the official number",
            },
            headers=csrf,
        )
        assert response.status_code == 200

    state = response.get_json()
    assert state["state"]["step"] == 5
    assert state["terminal"] is False
    assert "final" in state["state"]["prompt"].lower()

    final_response = client.post(
        "/api/session/respond",
        json={
            "session_id": session_id,
            "response": "I will end the call and verify independently",
        },
        headers=csrf,
    )
    assert final_response.status_code == 200
    assert final_response.get_json()["terminal"] is True


def test_progress_saves_the_final_score_when_uncertainty_ratio_recovers():
    client = app.test_client()
    csrf = headers(client)
    start = client.post(
        "/api/session/start",
        json={"scenario_id": "bank", "difficulty": "Basic"},
        headers=csrf,
    )
    session_id = start.get_json()["session_id"]

    for text in (
        "random gibberish",
        "I will verify using the official number",
        "I will verify using the official number",
        "I will verify using the official number",
        "I will verify using the official number",
    ):
        response = client.post(
            "/api/session/respond",
            json={"session_id": session_id, "response": text},
            headers=csrf,
        )
        assert response.status_code == 200

    report = client.get(f"/api/session/{session_id}/report").get_json()
    saved_session = next(
        item
        for item in client.get("/api/progress").get_json()["sessions"]
        if item["timestamp"] == report["timestamp"]
    )
    assert report["uncertain_ratio"] == 0.2
    assert report["score"]["final_score"] == 85
    assert saved_session["score"] == 85


def test_health_and_progress_summary():
    client = app.test_client()
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["mode"] == "local"

    progress = client.get("/api/progress")
    assert progress.status_code == 200
    assert "summary" in progress.get_json()


def test_input_validation_and_terminal_session_guard():
    client = app.test_client()
    csrf = headers(client)

    empty = client.post(
        "/api/session/respond",
        json={"session_id": "missing", "response": ""},
        headers=csrf,
    )
    assert empty.status_code == 400

    non_json = client.post(
        "/api/session/start",
        data="{}",
        headers=csrf,
    )
    assert non_json.status_code == 415


def test_session_start_does_not_expose_exception_details(monkeypatch):
    def fail_start(_scenario_id, _difficulty):
        raise ValueError("internal stack detail")

    monkeypatch.setattr(engine, "start", fail_start)
    client = app.test_client()
    response = client.post(
        "/api/session/start",
        json={"scenario_id": "bank", "difficulty": "Basic"},
        headers=headers(client),
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Invalid scenario or difficulty"}


def test_sensitive_input_is_masked_before_evaluation():
    masked = mask_sensitive_input("My OTP is 123456 and password is ExamplePass")
    assert "[MASKED]" in masked
    assert "123456" not in masked
    assert "OTP" in masked
    assert "ExamplePass" not in masked
    assert evaluator.classify(masked) == "disclosure_of_simulated_info"


def test_sensitive_long_and_grouped_numbers_are_masked():
    masked = mask_sensitive_input("Phone 12345678901, alternate 123 456 7890")
    assert "12345678901" not in masked
    assert "123 456 7890" not in masked


def test_csrf_tokens_remain_valid_after_many_tokens_are_issued():
    client = app.test_client()
    first_token = headers(client)["X-CSRF-Token"]
    for _ in range(1001):
        client.get("/api/csrf")

    response = client.post(
        "/api/progress/reset",
        json={},
        headers={"X-CSRF-Token": first_token},
    )
    assert response.status_code == 200


def test_api_404_and_cache_headers():
    client = app.test_client()
    response = client.get("/api/missing")
    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["error"] == "Endpoint not found"
    assert response.headers["Cache-Control"] == "no-store"


def test_api_rejects_unapproved_origins_and_sets_security_headers():
    client = app.test_client()
    blocked = client.get(
        "/api/health",
        headers={"Origin": "https://untrusted.example"},
    )
    assert blocked.status_code == 403

    response = client.get("/api/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
