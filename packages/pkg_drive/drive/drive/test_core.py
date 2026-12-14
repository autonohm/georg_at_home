"""Tests for core – run without ROS via pytest."""

import pytest

from drive.core import (
    ZERO,
    MotorGuard,
    effective_target,
    keep_publishing,
    limit_velocity,
    should_forward,
    step_towards,
)

STEP = 0.01  # 0.2 m/s² at 20 Hz
MAXIMUM = 0.47
FAST = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0)


def test_step_towards_is_limited_by_the_step():
    assert step_towards(0.0, 1.0, STEP, MAXIMUM) == pytest.approx(STEP)


def test_step_towards_reaches_a_close_target():
    assert step_towards(0.1, 0.105, STEP, MAXIMUM) == pytest.approx(0.105)


def test_step_towards_brakes_with_the_same_step():
    assert step_towards(0.3, 0.0, STEP, MAXIMUM) == pytest.approx(0.3 - STEP)


def test_step_towards_never_exceeds_the_maximum():
    assert step_towards(0.465, 1.0, STEP, MAXIMUM) == pytest.approx(MAXIMUM)


def test_step_towards_clamps_by_the_sign_of_the_new_value():
    # a step larger than the maximum crosses zero; the clamp must keep the new direction
    assert step_towards(0.1, -1.0, 0.5, 0.2) == pytest.approx(-0.2)


def test_limit_velocity_steps_every_axis_with_its_own_limits():
    steps = (STEP, STEP, STEP, 0.5, 0.5, 0.5)
    maximums = (MAXIMUM, MAXIMUM, 0.0, 0.0, 0.0, 1.55)
    target = (1.0, -1.0, 1.0, 1.0, 1.0, 1.0)
    assert limit_velocity(ZERO, target, steps, maximums) == pytest.approx(
        (STEP, -STEP, 0.0, 0.0, 0.0, 0.5)
    )


def test_effective_target_keeps_a_fresh_command():
    assert effective_target(FAST, silent_s=0.1, timeout_s=0.3) == FAST


def test_effective_target_is_zero_after_the_timeout():
    assert effective_target(FAST, silent_s=0.4, timeout_s=0.3) == ZERO


def test_should_forward_drops_a_repeated_zero():
    assert not should_forward(ZERO, ZERO)


def test_should_forward_passes_the_first_zero_after_motion():
    assert should_forward(FAST, ZERO)


def test_should_forward_passes_motion():
    assert should_forward(ZERO, FAST)


def test_keep_publishing_while_moving():
    assert keep_publishing(FAST, idle_s=60.0, hold_s=10.0)


def test_keep_publishing_zeros_during_the_hold():
    assert keep_publishing(ZERO, idle_s=9.0, hold_s=10.0)


def test_keep_publishing_stops_after_the_hold():
    assert not keep_publishing(ZERO, idle_s=11.0, hold_s=10.0)


def _guard_after_silence() -> MotorGuard:
    guard = MotorGuard()
    guard.on_status(motors_on=True)
    guard.on_silent()
    guard.on_status(motors_on=False)  # driver timeout, 1 s after the limiter went silent
    return guard


def test_motor_guard_wakes_the_motors_after_its_own_silence():
    assert _guard_after_silence().on_send()


def test_motor_guard_wakes_only_once():
    guard = _guard_after_silence()
    guard.on_send()
    assert not guard.on_send()


def test_motor_guard_ignores_off_reports_while_waking():
    guard = _guard_after_silence()
    guard.on_send()
    guard.on_status(motors_on=False)  # still switching on
    guard.on_silent()
    assert guard.on_send()


def test_motor_guard_keeps_a_manual_disable():
    guard = MotorGuard()
    guard.on_status(motors_on=True)
    guard.on_status(motors_on=False)  # disable button while the limiter sends
    guard.on_silent()
    assert not guard.on_send()


def test_motor_guard_waits_for_a_person_after_startup():
    guard = MotorGuard()
    guard.on_status(motors_on=False)  # driver starts with the motors off
    guard.on_silent()
    assert not guard.on_send()


def test_motor_guard_wakes_again_after_manual_enable():
    guard = MotorGuard()
    guard.on_status(motors_on=False)
    guard.on_status(motors_on=True)  # enable button
    guard.on_silent()
    assert guard.on_send()
