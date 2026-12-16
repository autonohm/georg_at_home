"""Integrate planar motion and deliver delayed velocity commands.

- Pose transforms body-frame displacement into map coordinates.
- PlanarBase rejects translations that collide with map geometry.
- CommandBuffer applies simulated controller latency and timeout.
"""

import math
from collections import deque
from typing import NamedTuple

from georg_sim.world import World

Velocity = tuple[float, float, float]
STOP = (0.0, 0.0, 0.0)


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


class PlanarBase:
    """Integrate velocity and raycast against the current map."""

    def __init__(self, world: World, start: Pose, radius: float) -> None:
        """Create a stopped circular base.

        Args:
            world: Collision geometry.
            start: Initial map pose.
            radius: Footprint radius in metres.
        """
        self.pose = start
        self.world = world
        self.radius = radius

    def step(self, velocity: Velocity, dt: float) -> Velocity:
        """Advance the base and reject translation into a wall.

        Args:
            velocity: Command in m/s and rad/s in the body frame.
            dt: Elapsed seconds.
        Returns:
            Executed body-frame velocity.
        """
        candidate = self.pose.advance(velocity, dt)
        if candidate[:2] != self.pose[:2] and not self.world.is_free(candidate[:2], self.radius):
            self.pose = self.pose._replace(yaw=candidate.yaw)
            return (0.0, 0.0, velocity[2])
        self.pose = candidate
        return velocity

    def place(self, pose: Pose) -> bool:
        """Put the stopped base at a pose if its footprint is on free floor.

        Args:
            pose: Target map pose.
        Returns:
            True if the base was moved there.
        """
        if not self.world.is_free(pose[:2], self.radius):
            return False
        self.pose = pose
        return True

    def rays(self, origin: tuple[float, float], angles: list[float], limit: float) -> list[float]:
        """Trace lidar beams from a sensor.

        Args:
            origin: Map coordinates in metres.
            angles: World headings in radians.
            limit: Maximum range in metres.
        Returns:
            Beam distances in metres.
        """
        return self.world.raycast_many(origin, angles, limit)


class CommandBuffer:
    """Queue velocity commands until their configured delivery time."""

    def __init__(self, latency: float, timeout: float) -> None:
        """Configure the simulated controller.

        Args:
            latency: Delay before delivery in seconds.
            timeout: Command lifetime after delivery in seconds.
        """
        self.latency = latency
        self.timeout = timeout
        self.pending: deque[tuple[float, Velocity]] = deque()
        self.current = (-math.inf, STOP)

    def push(self, now: float, command: Velocity) -> None:
        """Queue a command.

        Args:
            now: Reception time in seconds.
            command: Body-frame velocity in m/s and rad/s.
        """
        self.pending.append((now + self.latency, command))

    def at(self, now: float) -> Velocity:
        """Read the command that applies at this tick.

        Args:
            now: Current time in seconds.
        Returns:
            Most recently delivered velocity, or zero after timeout.
        """
        while self.pending and self.pending[0][0] <= now:
            self.current = self.pending.popleft()
        stamp, velocity = self.current
        return velocity if now - stamp <= self.timeout else STOP

    def clear(self) -> None:
        """Discard all commands when the simulator resets."""
        self.pending.clear()
        self.current = (-math.inf, STOP)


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
