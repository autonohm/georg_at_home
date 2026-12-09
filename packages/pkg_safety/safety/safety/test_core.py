"""Tests for the motion decision."""

from safety.core import decide_motion

MAP = ("map",)


def test_auto_approve_approves_a_map_goal():
    decision = decide_motion(True, "map", MAP)
    assert decision.approved
    assert "auto" in decision.reason


def test_without_auto_approve_every_motion_is_refused():
    assert not decide_motion(False, "map", MAP).approved
    assert not decide_motion(False, "", MAP).approved


def test_a_goal_in_another_frame_is_refused_even_with_auto_approve():
    decision = decide_motion(True, "odom", MAP)
    assert not decision.approved
    assert "odom" in decision.reason


def test_a_motion_without_goal_pose_is_approved():
    assert decide_motion(True, "", MAP).approved
