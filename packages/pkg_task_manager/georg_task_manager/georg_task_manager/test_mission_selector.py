"""Tests for the mission table: string ids, display names, building a mission."""

from georg_task_manager.mission_selector import MISSIONS, build_mission


def test_ids_are_snake_case_and_have_display_names():
    for mission_id, (label, factory) in MISSIONS.items():
        assert mission_id == mission_id.lower() and " " not in mission_id
        assert label and callable(factory)


def test_build_returns_tasks_for_known_and_none_for_unknown_ids():
    tasks = build_mission("safety_test")
    assert tasks and all(hasattr(task, "run") for task in tasks)
    assert build_mission("2") is None
    assert build_mission("") is None
