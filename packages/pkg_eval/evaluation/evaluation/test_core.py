"""Tests of the evaluation logic, without ROS."""

import pytest

from evaluation.core import ExpectedCall, FakeWorld, Thing, load_cases, things_from_world

CASES = {
    "cases": [
        {
            "instruction": "Fahr ins Bad",
            "complexity": "easy",
            "extra_calls": 0,
            "calls": [
                {"tool": "speak", "free": ["text"]},
                {"tool": "finish", "args": {"success": False}, "free": ["summary"]},
            ],
        }
    ]
}


def test_load_cases_reads_calls_with_exact_and_free_arguments():
    (case,) = load_cases(CASES)
    assert case.instruction == "Fahr ins Bad"
    assert case.extra_calls == 0
    assert case.calls == (
        ExpectedCall("speak", {}, ("text",)),
        ExpectedCall("finish", {"success": False}, ("summary",)),
    )


def test_load_cases_refuses_unknown_complexity_and_empty_calls():
    bad = {"cases": [dict(CASES["cases"][0], complexity="trivial")]}
    with pytest.raises(ValueError, match="complexity"):
        load_cases(bad)
    with pytest.raises(ValueError, match="no calls"):
        load_cases({"cases": [dict(CASES["cases"][0], calls=[])]})


def test_things_from_world_reads_scene_objects():
    world = {"scene_objects": {"b1": {"category": "bottle", "position": [1, 2, 0.7]}}}
    assert things_from_world(world) == [Thing("bottle", 1.0, 2.0)]


def test_fake_world_sees_only_near_things_and_remembers_looks():
    world = FakeWorld([Thing("bottle", 1.0, 0.0), Thing("mug", 5.0, 0.0)], (0.0, 0.0), 2.0)
    assert world.in_view() == [Thing("bottle", 1.0, 0.0)]
    assert world.recall(()) == []
    first = world.look()
    world.drive_to((5.0, 0.5))
    second = world.look()
    assert second > first
    assert world.recall(("mug",)) == [(Thing("mug", 5.0, 0.0), second)]
    assert [thing for thing, _ in world.recall(())] == [
        Thing("mug", 5.0, 0.0),
        Thing("bottle", 1.0, 0.0),
    ]
