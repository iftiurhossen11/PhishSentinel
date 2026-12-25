import json
from pathlib import Path


class DialogueEngine:
    def __init__(self, data_path=None):
        if data_path is None:
            data_path = Path(__file__).resolve().parent.parent / "data" / "scenarios.json"
        with open(data_path, "r", encoding="utf-8") as handle:
            self.scenarios = json.load(handle)

    def list_scenarios(self):
        return [
            {
                "id": scenario["id"],
                "title": scenario["title"],
                "learning_objective": scenario["learning_objective"],
                "difficulties": sorted(scenario["difficulties"].keys()),
                "warning_sign_categories": sorted({
                    warning
                    for dialogue in scenario["difficulties"].values()
                    for state in dialogue["states"].values()
                    for warning in state["warning_signs"]
                }),
            }
            for scenario in self.scenarios
        ]

    def start(self, scenario_id, difficulty):
        scenario = self._scenario(scenario_id)
        if difficulty not in scenario["difficulties"]:
            raise ValueError("Unsupported difficulty")
        dialogue = scenario["difficulties"][difficulty]
        first_id = dialogue["start"]
        state = dialogue["states"][first_id]
        return {
            "state_id": first_id,
            "prompt": state["prompt"],
            "warning_signs": state["warning_signs"],
            "high_risk": state["high_risk"],
            "step": 1,
            "total_steps": dialogue["total_steps"],
        }

    def next_state(self, scenario_id, difficulty, state_id, category):
        scenario = self._scenario(scenario_id)
        dialogue = scenario["difficulties"][difficulty]
        state = dialogue["states"][state_id]
        next_id = state.get("routes", {}).get(category, state.get("routes", {}).get("default"))
        if not next_id:
            raise ValueError("Dialogue route is missing")
        next_state = dialogue["states"][next_id]
        step = next_state.get("step", 1)
        return {
            "state_id": next_id,
            "prompt": next_state["prompt"],
            "warning_signs": next_state["warning_signs"],
            "high_risk": next_state["high_risk"],
            "step": step,
            "total_steps": dialogue["total_steps"],
            "terminal": next_state.get("terminal", False),
        }

    def _scenario(self, scenario_id):
        for scenario in self.scenarios:
            if scenario["id"] == scenario_id:
                return scenario
        raise ValueError("Unknown scenario")
