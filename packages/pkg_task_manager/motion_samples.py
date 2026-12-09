"""True motion of Georg in the simulation, for the safety and mission gates.

- Recorder: collects (wall time, true speed) from sim/ground_truth
- standstill_s, brake_start_s: when Georg stood still and when braking began after a trigger
- speed_at: last sampled speed at a time
"""

import math
import time

from nav_msgs.msg import Odometry
from rclpy.node import Node

STANDSTILL_MPS = 0.02
STANDSTILL_HOLD_S = 1.0
SPEED_TOLERANCE_MPS = 0.005


class Recorder:
    """Collects (wall time, speed) of the true motion from the simulator."""

    def __init__(self, node: Node) -> None:
        """Subscribe to the simulator's true odometry.

        Args:
            node: Node that owns the subscriptions.
        """
        self.truth: list[tuple[float, float]] = []
        node.create_subscription(Odometry, "sim/ground_truth", self.on_truth, 10)

    def on_truth(self, message: Odometry) -> None:
        """Store the true planar speed.

        Args:
            message: Simulated true odometry.
        """
        twist = message.twist.twist
        self.truth.append((time.time(), math.hypot(twist.linear.x, twist.linear.y)))


def standstill_s(truth: list[tuple[float, float]], t0: float) -> float | None:
    """Time after t0 from which the true speed stays below STANDSTILL_MPS for STANDSTILL_HOLD_S.

    Args:
        truth: (wall time in s, speed in m/s) samples.
        t0: Trigger time in s.

    Returns:
        Seconds after t0, None if Georg never stood still long enough.
    """
    since = None
    for stamp, speed in truth:
        if stamp < t0 or speed >= STANDSTILL_MPS:
            since = None
            continue
        since = stamp if since is None else since
        if stamp - since >= STANDSTILL_HOLD_S:
            return since - t0
    return None


def brake_start_s(truth: list[tuple[float, float]], t0: float, stop_s: float) -> float:
    """Time after t0 at which the true speed last was at least its value at the trigger.

    Holding the speed (e.g. twist_limiter repeating its input) counts as not braking.

    Args:
        truth: (wall time in s, true speed in m/s) samples.
        t0: Trigger time in s.
        stop_s: Standstill time after t0 in s.

    Returns:
        Seconds after t0 (0 if the speed fell right after the trigger).
    """
    at_trigger = speed_at(truth, t0)
    held = [t for t, v in truth if t0 <= t <= t0 + stop_s and v >= at_trigger - SPEED_TOLERANCE_MPS]
    return max(held, default=t0) - t0


def speed_at(samples: list[tuple[float, float]], t: float) -> float:
    """Last sampled speed at or before t.

    Args:
        samples: (wall time in s, speed in m/s) samples.
        t: Time in s.

    Returns:
        Speed in m/s, 0 without samples.
    """
    return next((v for s, v in reversed(samples) if s <= t), 0.0)
