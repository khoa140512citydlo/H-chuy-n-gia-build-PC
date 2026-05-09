from core.inference_engine import InferenceEngine
from core.working_memory import WorkingMemory


def test_working_memory_add_fact():
    wm = WorkingMemory({"purpose_gaming": 1.0})
    wm.add_fact("need_gaming_pc", 0.9)

    assert wm.has_fact("purpose_gaming")
    assert wm.has_fact("need_gaming_pc")
    assert wm.get_cf("need_gaming_pc") == 0.9


def test_inference_engine_fires_matching_rule():
    rules = [
        {
            "id": "R_TEST",
            "name": "Gaming Full HD",
            "conditions": ["purpose_gaming", "resolution_full_hd"],
            "conclusions": ["need_gaming_fullhd"],
            "cf": 0.9,
            "explanation": "Gaming Full HD cần GPU tầm trung.",
        }
    ]
    wm = WorkingMemory({"purpose_gaming": 1.0, "resolution_full_hd": 1.0})

    result = InferenceEngine(rules, wm).run()

    assert "need_gaming_fullhd" in result["final_facts"]
    assert result["certainty_scores"]["need_gaming_fullhd"] == 0.9
    assert result["fired_rules"][0]["id"] == "R_TEST"


def test_multi_step_inference_and_provenance():
    rules = [
        {
            "id": "R1",
            "priority": 5,
            "name": "Need GPU",
            "conditions": ["purpose_gaming"],
            "conclusions": ["need_mid_gpu"],
            "cf": 0.9,
            "explanation": "Gaming needs mid GPU.",
        },
        {
            "id": "R2",
            "priority": 5,
            "name": "Recommend RTX 4060",
            "conditions": ["need_mid_gpu"],
            "conclusions": ["recommend_gpu_rtx4060"],
            "cf": 0.8,
            "explanation": "RTX 4060 is suitable.",
        },
    ]
    wm = WorkingMemory({"purpose_gaming": 1.0})

    result = InferenceEngine(rules, wm).run()

    assert "recommend_gpu_rtx4060" in result["final_facts"]
    assert result["fact_provenance"]["recommend_gpu_rtx4060"]["generated_by"] == "R2"
    assert result["fact_provenance"]["recommend_gpu_rtx4060"]["parents"] == ["need_mid_gpu"]


def test_priority_fires_higher_priority_first():
    rules = [
        {"id": "LOW", "priority": 1, "conditions": ["a"], "conclusions": ["low"], "cf": 1.0},
        {"id": "HIGH", "priority": 10, "conditions": ["a"], "conclusions": ["high"], "cf": 1.0},
    ]
    result = InferenceEngine(rules, WorkingMemory({"a": 1.0})).run()

    assert result["fired_rules"][0]["id"] == "HIGH"


def test_second_pass_skips_already_fired_rules_and_uses_new_facts():
    rules = [
        {"id": "R1", "priority": 5, "conditions": ["a"], "conclusions": ["b"], "cf": 1.0},
        {"id": "R2", "priority": 5, "conditions": ["compatibility_fact"], "conclusions": ["c"], "cf": 0.9},
    ]
    wm = WorkingMemory({"a": 1.0})

    first = InferenceEngine(rules, wm, phase="initial").run()
    wm.add_fact("compatibility_fact", 1.0, source="compatibility_checker")
    second = InferenceEngine(rules, wm, fired_rule_ids={"R1"}, phase="compatibility").run()

    assert "b" in first["final_facts"]
    assert "c" in second["final_facts"]
    assert [rule["id"] for rule in second["fired_rules"]] == ["R2"]
    assert second["reasoning_trace"][0]["phase"] == "compatibility"
