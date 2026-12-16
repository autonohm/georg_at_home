"""Tests for the motion decision, the dead-man input and the heartbeats."""

from safety.core import Decision, base_allowed, motion_allowed, moving, operator_enabled, silent


def test_auto_approve_allows_motion():
    decision = motion_allowed(True, False)
    assert decision.allowed
    assert "auto" in decision.reason


def test_operator_enable_allows_motion_without_auto_approve():
    decision = motion_allowed(False, True)
    assert decision.allowed
    assert "operator" in decision.reason


def test_without_auto_approve_and_enable_motion_is_refused():
    decision = motion_allowed(False, False)
    assert not decision.allowed
    assert "does not hold" in decision.reason


def test_enable_holds_only_until_its_timeout():
    assert operator_enabled(10.0, 10.4, 0.5)
    assert not operator_enabled(10.0, 10.5, 0.5)


def test_no_enable_message_means_disabled():
    assert not operator_enabled(None, 0.0, 0.5)


def test_only_non_zero_commands_move():
    assert moving(0.1, 0.0, 0.0)
    assert moving(0.0, 0.0, -0.2)
    assert not moving(0.0, 0.0, 0.0)


def test_heartbeats_that_stopped_or_never_came_are_silent():
    beats = {"task_manager/heartbeat": 10.0, "mission_runner/heartbeat": None}
    assert silent(beats, 10.2, 0.5) == ["mission_runner/heartbeat"]
    assert silent(beats, 10.6, 0.5) == list(beats)


def test_base_needs_motion_allowed_and_every_heartbeat():
    allowed = Decision(True, "operator holds enable")
    assert base_allowed(allowed, []) == allowed
    refused = base_allowed(allowed, ["task_manager/heartbeat"])
    assert not refused.allowed
    assert refused.reason == "no heartbeat on task_manager/heartbeat"
    assert base_allowed(motion_allowed(False, False), ["x"]).reason == (
        "operator does not hold enable"
    )
