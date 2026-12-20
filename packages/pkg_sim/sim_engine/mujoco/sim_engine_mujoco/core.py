"""Integrate planar motion and deliver delayed velocity commands.

- PlanarBase rejects translations that collide with map geometry.
- CommandBuffer applies simulated controller latency and timeout.
"""

import math
from collections import deque

from sim_worlds.pose import Pose, Velocity
from sim_worlds.world import World

STOP = (0.0, 0.0, 0.0)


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
