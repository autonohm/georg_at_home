"""Tests for the motion decision and the dead-man input."""

from safety.core import motion_allowed, moving, operator_enabled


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
