"""Tests of scenario logic, without ROS."""

import pytest

from evaluation.core_scenario import RunFacts, judge, load_scenarios, vary_world

WORLD = {
    "objects": {
        "Start": {"type": "sim_start", "position": [3.0, 3.0]},
        "Sofa": {"type": "place", "position": [1.0, 7.0]},
    },
    "scene_objects": {"Flasche": {"category": "bottle", "position": [2.0, 6.8, 0.45]}},
}
RAW = {
    "scenarios": [
        {
            "name": "sofa",
            "instruction": "Fahr zum Sofa",
            "timeout_s": 300,
            "jitter": {"objects_m": 0.2, "start_m": 0.3},
            "success": {"outcome": "succeeded", "near_place": "Sofa", "tolerance_m": 0.5},
        }
    ]
}


def test_load_scenarios_reads_instruction_jitter_and_success():
    (scenario,) = load_scenarios(RAW)
    assert scenario.name == "sofa"
    assert scenario.object_jitter_m == 0.2
    assert scenario.start_jitter_m == 0.3
    assert scenario.success["near_place"] == "Sofa"


def test_load_scenarios_refuses_unknown_success_keys():
    bad = {"scenarios": [dict(RAW["scenarios"][0], success={"flies": True})]}
    with pytest.raises(ValueError, match="flies"):
        load_scenarios(bad)


def test_vary_world_moves_objects_and_start_within_jitter_and_is_repeatable():
    varied = vary_world(WORLD, 7, 0.2, 0.3)
    again = vary_world(WORLD, 7, 0.2, 0.3)
    assert varied == again
    assert varied != vary_world(WORLD, 8, 0.2, 0.3)
    bottle = varied["scene_objects"]["Flasche"]["position"]
    start = varied["objects"]["Start"]["position"]
    assert abs(bottle[0] - 2.0) <= 0.2 and abs(bottle[1] - 6.8) <= 0.2 and bottle[2] == 0.45
    assert abs(start[0] - 3.0) <= 0.3 and abs(start[1] - 3.0) <= 0.3
    assert varied["objects"]["Sofa"] == WORLD["objects"]["Sofa"]
    assert WORLD["scene_objects"]["Flasche"]["position"] == [2.0, 6.8, 0.45]


def test_judge_checks_outcome_place_motion_and_named_place():
    places = {"Sofa": (1.0, 7.0), "Esstisch": (0.5, 2.6)}
    facts = RunFacts("succeeded", (1.2, 7.1), 0.4, "Die Flasche liegt beim Sofa.")
    assert judge({"outcome": "succeeded", "near_place": "Sofa", "tolerance_m": 0.5}, facts, places)
    far = judge(
        {"outcome": "succeeded", "near_place": "Esstisch", "tolerance_m": 0.5}, facts, places
    )
    assert not far and "Esstisch" in far.reason
    assert not judge({"outcome": "failed"}, facts, places)
    assert not judge({"outcome": "succeeded", "max_speed_mps": 0.05}, facts, places)
    assert judge({"outcome": "succeeded", "says_place": "Sofa"}, facts, places)
