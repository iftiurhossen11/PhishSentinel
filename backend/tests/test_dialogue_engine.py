from modules.dialogue_engine import DialogueEngine


def test_all_scenarios_have_three_difficulties_and_five_decision_points():
    engine = DialogueEngine()
    assert len(engine.scenarios) == 5
    for scenario in engine.scenarios:
        assert set(scenario["difficulties"]) == {"Basic", "Intermediate", "Advanced"}
        for difficulty in ("Basic", "Intermediate", "Advanced"):
            dialogue = scenario["difficulties"][difficulty]
            assert dialogue["total_steps"] >= 5
            assert len(dialogue["states"]) >= 5


def test_dialogue_transition_is_deterministic():
    engine = DialogueEngine()
    first = engine.start("bank", "Basic")
    next_state = engine.next_state("bank", "Basic", first["state_id"], "refusal")
    again = engine.next_state("bank", "Basic", first["state_id"], "refusal")
    assert next_state == again
