"""Velocity limiting for a drive chain. Pure logic, no ROS.

- Velocity: six axes (linear x, y, z, angular x, y, z)
- step_towards / limit_velocity: one control step with acceleration and speed limits
- effective_target: falls back to zero when the input goes silent
- keep_publishing: zeros only for a while after the last motion
- should_forward: drops repeated zero commands
- MotorGuard: when the limiter may switch the motors on again
"""

Velocity = tuple[float, float, float, float, float, float]

ZERO: Velocity = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)


class MotorGuard:
    """Decides when the limiter may switch the motors on again.

    The motor driver switches the motors off after 1 s without a command. If they go off while
    the limiter still sends, a person switched them off (disable button) – then only a person
    switches them on again. If they go off after the limiter fell silent, the limiter wakes them
    on the next command.
    """

    def __init__(self) -> None:
        """Starts as sending, so motors that are off at startup wait for a person."""
        self.sending = True
        self.waking = False
        self.user_disabled = False

    def on_status(self, motors_on: bool) -> None:
        """Takes the motor state reported by the driver.

        Args:
            motors_on: True if the driver reports the motors as enabled.
        """
        if motors_on:
            self.waking = False
            self.user_disabled = False
            return
        if self.sending and not self.waking:
            self.user_disabled = True

    def on_silent(self) -> None:
        """Notes that the limiter stopped sending."""
        self.sending = False

    def on_send(self) -> bool:
        """Notes that the limiter sends and tells whether to switch the motors on first.

        Returns:
            True exactly once when sending resumes after a silence, unless a person switched
            the motors off.
        """
        wake = not self.sending and not self.user_disabled
        self.sending = True
        self.waking = self.waking or wake
        return wake


def step_towards(current: float, target: float, max_step: float, maximum: float) -> float:
    """Moves one value towards its target by at most one step and keeps it within the maximum.

    Args:
        current: Value sent last, e.g. in m/s.
        target: Requested value in the same unit.
        max_step: Largest change per step (acceleration times step period), same for speeding up
            and braking.
        maximum: Largest absolute value allowed; the limit is symmetric around zero.

    Returns:
        The next value.
    """
    step = max(-max_step, min(max_step, target - current))
    return max(-maximum, min(maximum, current + step))


def limit_velocity(
    current: Velocity, target: Velocity, max_steps: Velocity, maximums: Velocity
) -> Velocity:
    """Applies step_towards to all six axes.

    Args:
        current: Velocity sent last.
        target: Requested velocity.
        max_steps: Largest change per step for each axis.
        maximums: Largest absolute value for each axis.

    Returns:
        The next velocity.
    """
    return tuple(map(step_towards, current, target, max_steps, maximums))


def effective_target(target: Velocity, silent_s: float, timeout_s: float) -> Velocity:
    """Returns the target, or zero if no new command arrived for longer than the timeout.

    Args:
        target: Last received command.
        silent_s: Time since that command in seconds.
        timeout_s: Silence after which the robot brakes to zero, in seconds.

    Returns:
        The velocity to steer towards.
    """
    return ZERO if silent_s > timeout_s else target


def keep_publishing(velocity: Velocity, idle_s: float, hold_s: float) -> bool:
    """Tells whether to keep sending: while moving and for a while after the last motion.

    Args:
        velocity: Velocity about to be sent.
        idle_s: Time since the last non-zero velocity in seconds.
        hold_s: How long zeros are sent after the last motion, in seconds; covers pauses such
            as Nav2 planning so the motor driver stays enabled.

    Returns:
        True to send, False to stay silent.
    """
    return velocity != ZERO or idle_s < hold_s


def should_forward(last: Velocity, new: Velocity) -> bool:
    """Tells whether a command is passed on: everything except a zero that follows a zero.

    Args:
        last: Command passed on last.
        new: Command just received.

    Returns:
        False for a repeated zero, True otherwise.
    """
    return not (_is_zero(last) and _is_zero(new))


def _is_zero(velocity: Velocity) -> bool:
    return all(value == 0.0 for value in velocity)
