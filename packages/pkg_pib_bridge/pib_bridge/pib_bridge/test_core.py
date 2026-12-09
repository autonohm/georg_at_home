"""Tests for core.py: named poses, joint limits and step durations (no ROS)."""

import pytest

from pib_bridge.core import check_limits, pose_angles, pose_steps, step_duration_s

LIBRARY = {
    "poses": {"ruhe": {"elbow_right": -1.5}, "winken_a": {"elbow_right": -0.7}},
    "sequences": {"winken": ["winken_a", "ruhe"]},
}
LIMITS = {"default_min": -1.5708, "default_max": 1.5708, "motors": {"turn_head_motor": [-1.0, 1.0]}}


def test_pose_steps_resolves_sequence_pose_and_unknown():
    assert pose_steps("winken", LIBRARY) == ["winken_a", "ruhe"]
    assert pose_steps("ruhe", LIBRARY) == ["ruhe"]
    assert not pose_steps("tanzen", LIBRARY)


def test_pose_angles_are_floats_and_empty_for_unknown():
    assert pose_angles("ruhe", LIBRARY) == {"elbow_right": -1.5}
    assert not pose_angles("tanzen", LIBRARY)


def test_check_limits_uses_motor_limit_before_default():
    assert not check_limits({"elbow_right": 1.5, "turn_head_motor": 1.0}, LIMITS)
    bad = check_limits({"turn_head_motor": 1.2, "elbow_right": -1.6}, LIMITS)
    assert len(bad) == 2
    assert bad[0].startswith("turn_head_motor=1.20")


def test_step_duration_follows_largest_move_and_is_capped():
    assert step_duration_s({"a": 1.0, "b": 0.5}, {"a": 0.0}, 1.0) == pytest.approx(1.3)
    assert step_duration_s({"a": 0.0}, {"a": 0.0}, 1.0) == pytest.approx(0.3)
    assert step_duration_s({"a": 3.0}, {}, 0.1) == pytest.approx(5.0)
