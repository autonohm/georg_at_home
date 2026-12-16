"""Decides whether Georg may move (L4, independent of the brain). No ROS in here.

- Decision: allowed flag and reason
- operator_enabled: whether the dead-man input was held recently enough
- motion_allowed: auto approval (sim) or operator enable
- silent: heartbeats that stopped
- base_allowed: motion allowed and every commander of the base alive
- moving: whether a velocity command asks for motion
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    """Whether Georg may move now.

    Attributes:
        allowed: True if motion may reach the motors.
        reason: Why, in one short sentence (logged and published).
    """

    allowed: bool
    reason: str


def operator_enabled(last_enable_s: float | None, now_s: float, timeout_s: float) -> bool:
    """Tells whether the operator's dead-man input still holds.

    Args:
        last_enable_s: Time of the last "enabled" message [s]; None if none came yet.
        now_s: Current time on the same clock [s].
        timeout_s: How long one message holds [s].

    Returns:
        True if the last "enabled" message is younger than timeout_s.
    """
    return last_enable_s is not None and now_s - last_enable_s < timeout_s


def motion_allowed(auto_approve: bool, enabled: bool) -> Decision:
    """Decide whether motion may reach the motors.

    Args:
        auto_approve: True allows every motion (simulation only).
        enabled: True while the operator holds the dead-man input.

    Returns:
        The decision with its reason.
    """
    if auto_approve:
        return Decision(True, "auto-approved (simulation)")
    if enabled:
        return Decision(True, "operator holds enable")
    return Decision(False, "operator does not hold enable")


def silent(last_beats_s: dict[str, float | None], now_s: float, timeout_s: float) -> list[str]:
    """Finds the heartbeats that stopped or never came.

    Args:
        last_beats_s: Heartbeat topic -> time of its last message [s]; None if none came yet.
        now_s: Current time on the same clock [s].
        timeout_s: How long one heartbeat holds [s].

    Returns:
        The silent topics, in the given order.
    """
    return [
        topic
        for topic, last_s in last_beats_s.items()
        if not operator_enabled(last_s, now_s, timeout_s)
    ]


def base_allowed(motion: Decision, silent_beats: list[str]) -> Decision:
    """Decide whether the base may move: motion allowed and its commanders alive.

    A dead task manager or mission runner cannot cancel its Nav2 goal any more, so the base
    stops instead of driving on (and does not resume the old goal when it restarts).

    Args:
        motion: Decision of motion_allowed.
        silent_beats: Heartbeats that stopped (see silent).

    Returns:
        The decision with its reason.
    """
    if not motion.allowed:
        return motion
    if silent_beats:
        return Decision(False, "no heartbeat on " + ", ".join(silent_beats))
    return motion


def moving(linear_x: float, linear_y: float, angular_z: float) -> bool:
    """Tells whether a velocity command asks the base to move.

    Args:
        linear_x: Forward speed [m/s].
        linear_y: Sideways speed [m/s].
        angular_z: Turn rate [rad/s].

    Returns:
        True for any non-zero component.
    """
    return any(value != 0.0 for value in (linear_x, linear_y, angular_z))
