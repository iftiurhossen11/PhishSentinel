import os
import sys
import tempfile
from pathlib import Path

TEST_TEMP_DIR = tempfile.TemporaryDirectory(prefix="phishsentinel-tests-")
os.environ["PHISH_DB_PATH"] = str(Path(TEST_TEMP_DIR.name) / "test.db")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app, engine, mask_sensitive_input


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

    for text in ("random gibberish", "random gibberish", "I refuse"):
        response = client.post(
            "/api/session/respond",
            json={"session_id": session_id, "response": text},
            headers=csrf,
        )
        assert response.status_code == 200

    report = client.get(f"/api/session/{session_id}/report")
    assert report.status_code == 200
    assert report.get_json()["band"] is None
    assert report.get_json()["score"]["final_score"] is None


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


def test_api_404_and_cache_headers():
    client = app.test_client()
    response = client.get("/api/missing")
    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["error"] == "Endpoint not found"
    assert response.headers["Cache-Control"] == "no-store"
