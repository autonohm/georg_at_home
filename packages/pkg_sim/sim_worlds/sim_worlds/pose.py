"""Planar pose of the robot and its maths, shared by the simulator parts. No ROS in here.

- Pose: x and y in metres, yaw in radians; advance integrates a body-frame velocity
- yaw_of: yaw of an orientation quaternion
"""

import math
from typing import NamedTuple

Velocity = tuple[float, float, float]


class Pose(NamedTuple):
    """Planar x and y in metres, with yaw in radians."""

    x: float
    y: float
    yaw: float

    def advance(self, velocity: Velocity, dt: float) -> "Pose":
        """Integrate a body-frame command over one tick.

        Args:
            velocity: Forward and left speeds in m/s and yaw rate in rad/s.
            dt: Elapsed seconds.
        Returns:
            Map pose after the tick.
        """
        vx, vy, wz = velocity
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        yaw = self.yaw + wz * dt
        return Pose(
            self.x + (vx * c - vy * s) * dt,
            self.y + (vx * s + vy * c) * dt,
            math.atan2(math.sin(yaw), math.cos(yaw)),
        )


def yaw_of(x: float, y: float, z: float, w: float) -> float:
    """Yaw of an orientation quaternion.

    Args:
        x: Quaternion x.
        y: Quaternion y.
        z: Quaternion z.
        w: Quaternion w.
    Returns:
        Rotation about z in radians.
    """
    return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))
