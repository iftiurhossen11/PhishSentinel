import json
import re
from pathlib import Path


class ResponseEvaluator:
    def __init__(self, rules_path=None):
        if rules_path is None:
            rules_path = Path(__file__).resolve().parent.parent / "data" / "response_rules.json"
        with open(rules_path, "r", encoding="utf-8") as handle:
            self.rules = json.load(handle)

    def classify(self, text):
        normalized = text.strip().lower()
        if not normalized:
            return "uncertain"

        categories = self.rules["categories"]
        for category in (
            "disclosure_of_simulated_info",
            "unverified_payment_or_remote_access",
            "independent_verification",
            "refusal",
            "ending_interaction",
            "cautious_delay",
            "clarification",
        ):
            if self._matches(normalized, categories[category]):
                return category
        return "uncertain"

    def warning_indicators(self, prompt):
        text = prompt.lower()
        found = []
        for indicator in self.rules["warning_sign_patterns"]:
            if re.search(indicator["pattern"], text, re.I):
                found.append(indicator["name"])
        return sorted(set(found))

    def evaluate(self, text, prompt, high_risk=False):
        category = self.classify(text)
        indicators = self.warning_indicators(prompt)
        return {
            "category": category,
            "warning_sign_indicators": indicators,
            "high_risk": bool(high_risk),
        }

    def _matches(self, text, patterns):
        return any(re.search(pattern, text, re.I) for pattern in patterns)
