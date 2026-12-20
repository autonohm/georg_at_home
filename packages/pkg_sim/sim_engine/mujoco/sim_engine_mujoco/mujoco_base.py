"""Drive the planar MuJoCo model and trace lidar rays against its contacts geometry."""

import math
from contextlib import nullcontext

import mujoco.viewer
import numpy as np

import mujoco
from sim_engine_mujoco.mjcf import build_mjcf
from sim_worlds.pose import Pose, Velocity
from sim_worlds.world import Point, World


class MuJoCoBase:
    """Expose the MuJoCo model through the simulator's motion and lidar operations."""

    def __init__(self, world: World, start: Pose, radius: float, viewer: bool = False) -> None:
        """Load the compiled model at its start keyframe.

        Args:
            world: Map geometry.
            start: Initial map pose.
            radius: Footprint radius in metres.
            viewer: Open a passive MuJoCo viewer.
        """
        self.world, self.radius = world, radius
        self.model = mujoco.MjModel.from_xml_string(build_mjcf(world, start, radius))
        self.data = mujoco.MjData(self.model)
        self.base_id = self.model.body("base").id
        self.lidar_site = self.model.site("lidar").id
        self.reset()
        self.viewer = mujoco.viewer.launch_passive(self.model, self.data) if viewer else None
        if self.viewer:
            self.viewer.cam.lookat[:] = (start.x, start.y, 0)
            self.viewer.cam.distance, self.viewer.cam.elevation = 8.0, -60.0

    @property
    def pose(self) -> Pose:
        """Read the true map pose.

        Returns:
            Position in metres and wrapped yaw in radians.
        """
        x, y, yaw = map(float, self.data.qpos[:3])
        return Pose(x, y, math.atan2(math.sin(yaw), math.cos(yaw)))

    def reset(self) -> None:
        """Restore the start keyframe and refresh sensor transforms."""
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
        mujoco.mj_forward(self.model, self.data)

    def place(self, pose: Pose) -> bool:
        """Put the stopped base at a pose if its footprint is on free floor.

        Args:
            pose: Target map pose.
        Returns:
            True if the base was moved there.
        """
        if not self.world.is_free(pose[:2], self.radius):
            return False
        self.data.qpos[:3] = pose
        self.data.qvel[:] = 0.0
        mujoco.mj_forward(self.model, self.data)
        return True

    def step(self, velocity: Velocity, dt: float) -> Velocity:
        """Integrate actuator commands and contacts.

        Args:
            velocity: Forward, lateral and angular speed in m/s and rad/s.
            dt: Requested duration in seconds.
        Returns:
            Measured body-frame velocity after integration.
        """
        vx, vy, wz = velocity
        c, s = math.cos(self.pose.yaw), math.sin(self.pose.yaw)
        count = max(1, min(50, round(dt / self.model.opt.timestep)))
        with self.viewer.lock() if self.viewer else nullcontext():
            self.data.ctrl[:] = (vx * c - vy * s, vx * s + vy * c, wz)
            mujoco.mj_step(self.model, self.data, nstep=count)
        if self.viewer and self.viewer.is_running():
            self.viewer.sync()
        c, s = math.cos(self.pose.yaw), math.sin(self.pose.yaw)
        vx, vy, wz = map(float, self.data.qvel[:3])
        return vx * c + vy * s, -vx * s + vy * c, wz

    def rays(self, origin: Point, angles: list[float], limit: float) -> list[float]:
        """Trace a fan of horizontal rays at the lidar mounting height.

        Args:
            origin: Map coordinates in metres.
            angles: World headings in radians.
            limit: Maximum range in metres.
        Returns:
            Distance in metres per ray, with infinity for misses.
        """
        directions = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(len(angles))))
        position = np.array([*origin, self.data.site_xpos[self.lidar_site][2]])
        hits = np.zeros(len(angles), dtype=np.int32)
        distances = np.zeros(len(angles))
        mujoco.mj_multiRay(
            self.model,
            self.data,
            position,
            directions.ravel(),
            None,
            True,
            self.base_id,
            hits,
            distances,
            None,
            len(angles),
            limit,
        )
        return np.where((distances >= 0) & (distances <= limit), distances, np.inf).tolist()
