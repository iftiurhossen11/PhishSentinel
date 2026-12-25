import json
from pathlib import Path


class ScoringEngine:
    def __init__(self, weights_path=None):
        if weights_path is None:
            weights_path = Path(__file__).resolve().parent.parent / "data" / "score_weights.json"
        with open(weights_path, "r", encoding="utf-8") as handle:
            weights = json.load(handle)
        self.weights = weights

    def score(self, events):
        penalty_keys = set()
        penalties = []
        has_disclosure = False
        has_unverified_action = False

        for event in events:
            category = event["category"]
            event_id = event["event_id"]
            high_risk = event.get("high_risk", False)
            warning_signs = event.get("warning_signs", [])

            if category == "disclosure_of_simulated_info":
                has_disclosure = True
                self._add_penalty(
                    penalties, penalty_keys, event_id,
                    "Discloses a simulated credential or verification code",
                    "disclosure", self.weights["disclosure"]
                )
            if category == "unverified_payment_or_remote_access":
                has_unverified_action = True
                self._add_penalty(
                    penalties, penalty_keys, event_id,
                    "Agrees to an unverified payment, transfer, or remote-access action",
                    "unverified_action", self.weights["unverified_action"]
                )
            if high_risk and category not in ("refusal", "independent_verification"):
                self._add_penalty(
                    penalties, penalty_keys, event_id,
                    "Fails to use an independent verification channel after a high-risk request",
                    "verification", self.weights["verification"]
                )
            if warning_signs and category in (
                "disclosure_of_simulated_info",
                "unverified_payment_or_remote_access",
            ):
                self._add_penalty(
                    penalties, penalty_keys, event_id,
                    "Ignores a clearly presented warning sign and continues compliance",
                    "ignored_warning", self.weights["ignored_warning"]
                )

        base = max(0, 100 - sum(item["deduction"] for item in penalties))
        critical = has_disclosure or has_unverified_action
        final_score = min(base, 49) if critical else base
        band = self.band(final_score)
        return {
            "base_score": base,
            "final_score": final_score,
            "critical_failure": critical,
            "band": band,
            "penalties": penalties,
        }

    def band(self, score):
        if 80 <= score <= 100:
            return "Strong Resistance"
        if 50 <= score <= 79:
            return "Needs Caution"
        return "High-Risk Decisions"

    def _add_penalty(self, penalties, keys, event_id, reason, kind, deduction):
        key = (kind, event_id)
        if key in keys:
            return
        keys.add(key)
        penalties.append({"reason": reason, "event_id": event_id, "deduction": deduction})
