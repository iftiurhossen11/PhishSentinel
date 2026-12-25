import json
import os
import re
import secrets
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

sys.path.insert(0, str(Path(__file__).resolve().parent))

from modules.dialogue_engine import DialogueEngine
from modules.evaluator import ResponseEvaluator
from modules.progress import ProgressStore
from modules.report_generator import ReportGenerator
from modules.scoring import ScoringEngine


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

allowed_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://127.0.0.1:5173,http://localhost:5173",
).strip().split(",")
allowed_origins = [origin.strip() for origin in allowed_origins if origin.strip()]
CORS(app, resources={r"/api/*": {"origins": allowed_origins}}, supports_credentials=True)

engine = DialogueEngine()
evaluator = ResponseEvaluator()
scoring = ScoringEngine()
reports = ReportGenerator()
db_path = os.getenv("PHISH_DB_PATH", str(Path(__file__).resolve().parent / "data" / "phishsentinel.db"))
progress_store = ProgressStore(db_path)

sessions = {}
csrf_tokens = {}
SESSION_TTL = timedelta(minutes=int(os.getenv("SESSION_TTL_MINUTES", "30")))

SENSITIVE_PATTERNS = [
    re.compile(r"(?<!\d)(?:\d[ -]?){3,}\d(?!\d)"),
]
SENSITIVE_LABEL_PATTERN = re.compile(
    r"(?i)(?P<label>\b(?:otp|pin|password|passwd|passcode|verification\s+code|"
    r"security\s+code|one[- ]time\s+code|national\s+id|id\s+number|"
    r"account\s+number|card\s+number|cvv|cvc|routing\s+number)\b)"
    r"(?P<separator>\s*(?:(?:is|are)\s+|[:=]\s*)?)(?P<value>\S[^,\n]*)"
)


def mask_sensitive_input(text):
    masked = text
    for pattern in SENSITIVE_PATTERNS:
        masked = pattern.sub("[MASKED]", masked)
    masked = SENSITIVE_LABEL_PATTERN.sub(
        lambda match: f"{match.group('label')}{match.group('separator')}[MASKED]",
        masked,
    )
    return masked


def purge_expired_sessions():
    now = datetime.now(timezone.utc)
    expired = []
    for session_id, session in sessions.items():
        try:
            started = datetime.fromisoformat(session["timestamp"])
        except (TypeError, ValueError):
            continue
        if now - started > SESSION_TTL:
            expired.append(session_id)
    for session_id in expired:
        sessions.pop(session_id, None)
    expired_tokens = [
        token
        for token, issued_at in csrf_tokens.items()
        if now - issued_at > SESSION_TTL
    ]
    for token in expired_tokens:
        csrf_tokens.pop(token, None)


def require_csrf():
    token = request.headers.get("X-CSRF-Token")
    if not token or token not in csrf_tokens:
        return jsonify({"error": "Invalid or missing CSRF token"}), 403
    return None


def current_origin_allowed():
    origin = request.headers.get("Origin")
    if not origin:
        return True
    return origin in allowed_origins


@app.before_request
def security_checks():
    purge_expired_sessions()
    if request.path.startswith("/api/") and not current_origin_allowed():
        return jsonify({"error": "Origin not allowed"}), 403
    if request.method == "POST":
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 415
        return require_csrf()


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"error": "Request body is too large"}), 413


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint not found"}), 404
    return jsonify({"error": "Not found"}), 404


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "mode": "local", "external_api": False})


@app.get("/api/csrf")
def csrf():
    token = secrets.token_urlsafe(32)
    csrf_tokens[token] = datetime.now(timezone.utc)
    return jsonify({"csrf_token": token})


@app.get("/api/scenarios")
def scenarios():
    return jsonify({"scenarios": engine.list_scenarios()})


@app.post("/api/session/start")
def start_session():
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400
    scenario_id = str(body.get("scenario_id", "")).strip()[:64]
    difficulty = str(body.get("difficulty", "")).strip()[:32]
    try:
        initial = engine.start(scenario_id, difficulty)
    except ValueError:
        return jsonify({"error": "Invalid scenario or difficulty"}), 400

    session_id = str(uuid.uuid4())
    scenario = next(item for item in engine.scenarios if item["id"] == scenario_id)
    sessions[session_id] = {
        "session_id": session_id,
        "scenario_id": scenario_id,
        "scenario_title": scenario["title"],
        "difficulty": difficulty,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "state_id": initial["state_id"],
        "events": [],
        "category_counts": {},
        "step": initial["step"],
        "total_steps": initial["total_steps"],
        "terminal": False,
        "score": None,
        "guidance": [],
        "progress_saved": False,
    }
    return jsonify({
        "session_id": session_id,
        "state": initial,
        "warning": "Do not enter real personal or financial information.",
        "scenario": {
            "id": scenario_id,
            "title": scenario["title"],
            "learning_objective": scenario["learning_objective"],
        },
    })


@app.post("/api/session/respond")
def respond_session():
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400
    session_id = str(body.get("session_id", "")).strip()[:64]
    response_text = str(body.get("response", "")).strip()
    if not response_text:
        return jsonify({"error": "Response is required"}), 400
    if len(response_text) > 500:
        return jsonify({"error": "Response exceeds 500 characters"}), 400
    session = sessions.get(session_id)
    if not session:
        return jsonify({"error": "Unknown or expired session"}), 404
    if session["terminal"]:
        return jsonify({"error": "Session has already completed"}), 409

    masked_text = mask_sensitive_input(response_text)
    del response_text
    state_id = session["state_id"]
    scenario_id = session["scenario_id"]
    difficulty = session["difficulty"]
    current = next(
        state
        for state in engine.scenarios
        if state["id"] == scenario_id
    )
    dialogue_state = current["difficulties"][difficulty]["states"][state_id]
    evaluation = evaluator.evaluate(
        masked_text,
        dialogue_state["prompt"],
        dialogue_state["high_risk"],
    )
    category = evaluation["category"]
    event_id = f"evt-{len(session['events']) + 1}"
    event = {
        "event_id": event_id,
        "category": category,
        "high_risk": evaluation["high_risk"],
        "warning_signs": evaluation["warning_sign_indicators"],
    }
    session["events"].append(event)
    session["category_counts"][category] = session["category_counts"].get(category, 0) + 1

    next_state = engine.next_state(scenario_id, difficulty, state_id, category)
    session["state_id"] = next_state["state_id"]
    session["step"] = next_state["step"]
    session["terminal"] = next_state["terminal"]

    uncertain_count = session["category_counts"].get("uncertain", 0)
    incomplete = uncertain_count / len(session["events"]) > 0.30
    if incomplete:
        score = None
        guidance = ["Because more than 30% of responses are uncertain, this session is incomplete and is not scored."]
        band = None
    elif next_state["terminal"]:
        score = scoring.score(session["events"])
        guidance = build_guidance(session["category_counts"])
        band = score["band"]
    else:
        score = scoring.score(session["events"])
        guidance = build_guidance(session["category_counts"])
        band = None

    session["score"] = score
    session["guidance"] = guidance

    if next_state["terminal"] and not session["progress_saved"]:
        final_score = score["final_score"] if score else None
        progress_store.save(
            session_id,
            scenario_id,
            difficulty,
            session["timestamp"],
            final_score,
            json.dumps(session["category_counts"], sort_keys=True),
        )
        session["progress_saved"] = True

    return jsonify({
        "state": next_state,
        "evaluation": {
            "category": category,
            "warning_sign_indicators": evaluation["warning_sign_indicators"],
        },
        "checkpoint": build_checkpoint_feedback(category),
        "score": score,
        "band": band,
        "guidance": guidance,
        "uncertain_ratio": round(uncertain_count / len(session["events"]), 4),
        "incomplete_reason": (
            "More than 30% of responses were uncertain."
            if incomplete
            else None
        ),
        "incomplete": incomplete,
        "terminal": next_state["terminal"],
    })


def build_guidance(category_counts):
    guidance = []
    if category_counts.get("independent_verification", 0):
        guidance.append("Good: you used or considered an independent verification channel.")
    if category_counts.get("cautious_delay", 0):
        guidance.append("Good: pausing gives you time to verify instead of reacting.")
    if category_counts.get("refusal", 0):
        guidance.append("Good: refusing a pressure-based request is a strong protective action.")
    if not guidance:
        guidance.append("Pause, use the organization's number or app, and never share codes or act under pressure.")
    guidance.append("Do not install remote-access software or transfer money at an unknown caller's direction.")
    return guidance


def build_checkpoint_feedback(category):
    feedback = {
        "refusal": {
            "tone": "positive",
            "title": "Strong boundary",
            "message": "A clear refusal reduces pressure and prevents the caller from continuing the request.",
        },
        "independent_verification": {
            "tone": "positive",
            "title": "Independent verification",
            "message": "Using an official number or app from a trusted source is a strong protective action.",
        },
        "cautious_delay": {
            "tone": "positive",
            "title": "Pause is useful",
            "message": "A pause gives you time to verify the claim instead of responding under urgency.",
        },
        "clarification": {
            "tone": "neutral",
            "title": "Ask for verification",
            "message": "Questions are useful, but pair them with independent verification before sharing or paying.",
        },
        "ending_interaction": {
            "tone": "positive",
            "title": "Safe exit",
            "message": "Ending an unverified interaction is an effective way to stop the pressure.",
        },
        "disclosure_of_simulated_info": {
            "tone": "warning",
            "title": "Sensitive action",
            "message": "Never share OTPs, passwords, PINs, or verification codes. End the call and verify independently.",
        },
        "unverified_payment_or_remote_access": {
            "tone": "danger",
            "title": "High-risk action",
            "message": "Do not pay or grant remote access based on an unexpected caller. Verify using a trusted channel.",
        },
        "uncertain": {
            "tone": "neutral",
            "title": "Need more clarity",
            "message": "Use a direct response such as a refusal, a verification step, or a request to pause.",
        },
    }
    return feedback.get(category, feedback["uncertain"])


@app.get("/api/session/<session_id>/report")
def get_report(session_id):
    session = sessions.get(session_id)
    if not session:
        return jsonify({"error": "Unknown or expired session"}), 404
    uncertain_count = session["category_counts"].get("uncertain", 0)
    incomplete = (
        session["terminal"]
        and len(session["events"])
        and uncertain_count / len(session["events"]) > 0.30
    )
    score = session["score"]
    report = {
        "session_id": session["session_id"],
        "scenario_id": session["scenario_id"],
        "scenario_title": session["scenario_title"],
        "difficulty": session["difficulty"],
        "timestamp": session["timestamp"],
        "category_counts": session["category_counts"],
        "uncertain_ratio": (
            round(session["category_counts"].get("uncertain", 0) / len(session["events"]), 4)
            if session["events"]
            else 0
        ),
        "incomplete_reason": (
            "More than 30% of responses were uncertain."
            if incomplete
            else None
        ),
        "score": score or {"base_score": None, "final_score": None, "critical_failure": False, "band": None, "penalties": []},
        "band": None if incomplete else (score["band"] if score else None),
        "guidance": session["guidance"],
    }
    export_format = request.args.get("format", "json").lower()
    if export_format == "markdown":
        return app.response_class(
            reports.markdown_report(report),
            mimetype="text/markdown",
            headers={"Content-Disposition": f"attachment; filename={session_id}.md"},
        )
    return jsonify(report)


@app.get("/api/progress")
def progress():
    return jsonify({
        "sessions": progress_store.progress(),
        "summary": progress_store.summary(),
    })


@app.post("/api/progress/reset")
def reset_progress():
    progress_store.reset()
    sessions.clear()
    return jsonify({"status": "reset"})


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5000"))
    app.run(host=host, port=port, debug=False)
