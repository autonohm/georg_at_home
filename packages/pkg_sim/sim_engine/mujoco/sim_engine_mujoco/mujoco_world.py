"""Georg in a MuJoCo world: drive the base, move the pib motors, trace lidar rays.

- MuJoCoWorld: robot spec attached to a world spec, with the simulator's base operations
  (pose, place, step, rays, reset) and the motors of pib-backend (set_motors, motor_centideg)
"""

import math
from collections.abc import Iterable

import numpy as np

import mujoco
from pib_model.mapping import MotorMapping
from sim_engine_mujoco.robot_mjcf import ROBOT_GROUP
from sim_worlds.pose import Pose, Velocity
from sim_worlds.world import Point

BASE_ACTUATORS = ("vx", "vy", "wz")
MAX_SUBSTEPS = 50
RAY_GROUPS = np.array([g != ROBOT_GROUP for g in range(6)], dtype=np.uint8)  # rays skip Georg


class MuJoCoWorld:
    """Simulate the whole Georg in a world."""

    def __init__(
        self, robot: mujoco.MjSpec, world: mujoco.MjSpec, start: Pose, mapping: MotorMapping
    ) -> None:
        """Attach the robot to the world, compile and put the base at the start (see hold).

        Args:
            robot: Georg (robot_mjcf.robot_spec).
            world: World scene (walls, furniture); its options (timestep, integrator) apply.
            start: Map pose of base_footprint.
            mapping: Motor <-> joint conversion of pib.
        """
        world.attach(robot, prefix="", frame=world.worldbody.add_frame())
        self.model = world.compile()
        self.data = mujoco.MjData(self.model)
        self.mapping = mapping
        self.base_qpos = [self.model.joint(name).qposadr[0] for name in ("x", "y", "yaw")]
        self.base_ctrl = [self.model.actuator(name).id for name in BASE_ACTUATORS]
        self.laser_body = self.model.body("laser1_frame").id
        self.data.qpos[self.base_qpos] = start
        mujoco.mj_forward(self.model, self.data)
        self.initial = (self.data.qpos.copy(), self.data.ctrl.copy())

    @property
    def pose(self) -> Pose:
        """Read the true map pose of base_footprint.

        Returns:
            Position in metres and wrapped yaw in radians.
        """
        x, y, yaw = (float(self.data.qpos[i]) for i in self.base_qpos)
        return Pose(x, y, math.atan2(math.sin(yaw), math.cos(yaw)))

    def place(self, pose: Pose) -> bool:
        """Put the stopped base at a pose unless Georg would overlap the world there.

        Args:
            pose: Target map pose.
        Returns:
            True if Georg was moved there.
        """
        before = self.data.qpos.copy()
        self.data.qpos[self.base_qpos] = pose
        self.data.qvel[:] = 0.0
        mujoco.mj_forward(self.model, self.data)
        if any(self._touches_world(c) for c in self.data.contact[: self.data.ncon]):
            self.data.qpos[:] = before
            mujoco.mj_forward(self.model, self.data)
            return False
        return True

    def hold(self, targets: dict[str, float]) -> None:
        """Set motors and their joints at once and keep that as the reset state.

        Args:
            targets: Motor angle in radians per motor name (pib-backend units).
        Raises:
            ValueError: Georg in this posture overlaps the world at his pose.
        """
        self.set_motors(targets.items())
        for motor in targets:
            joint = self.model.actuator(motor).trnid[0]
            self.data.qpos[self.model.jnt_qposadr[joint]] = self.data.ctrl[
                self.model.actuator(motor).id
            ]
        if not self.place(self.pose):
            raise ValueError(f"Georg overlaps the world at {self.pose} in this posture")
        self.initial = (self.data.qpos.copy(), self.data.ctrl.copy())

    def reset(self) -> None:
        """Restore the start pose and posture, stopped."""
        self.data.qpos[:], self.data.ctrl[:] = (array.copy() for array in self.initial)
        self.data.qvel[:] = 0.0
        mujoco.mj_forward(self.model, self.data)

    def set_motors(self, targets: Iterable[tuple[str, float]]) -> list[str]:
        """Command motor targets, all or none (like pib-backend's apply_joint_trajectory).

        Args:
            targets: Motor name and angle in radians.
        Returns:
            Unknown motor names; empty when the targets were taken.
        """
        targets = list(targets)
        unknown = [name for name, _ in targets if name not in self.mapping.driven]
        for name, radians in [] if unknown else targets:
            joint = self.mapping.motor_to_joint_rad(name, math.degrees(radians) * 100.0)
            self.data.ctrl[self.model.actuator(name).id] = joint
        return unknown

    def motor_centideg(self) -> dict[str, float]:
        """Measure the motor angles.

        Returns:
            Position in centidegrees per motor name (pib-backend joint_states).
        """
        angles = {}
        for motor in self.mapping.motor_names:
            joint = self.model.actuator(motor).trnid[0]
            radians = float(self.data.qpos[self.model.jnt_qposadr[joint]])
            angles[motor] = self.mapping.joint_rad_to_motor_centideg(motor, radians)
        return angles

    def step(self, velocity: Velocity, dt: float) -> Velocity:
        """Integrate base command, motors and contacts.

        Args:
            velocity: Forward, lateral and angular speed in m/s and rad/s (body frame).
            dt: Requested duration in seconds.
        Returns:
            Measured body-frame velocity after integration.
        """
        vx, vy, wz = velocity
        c, s = math.cos(self.pose.yaw), math.sin(self.pose.yaw)
        self.data.ctrl[self.base_ctrl] = (vx * c - vy * s, vx * s + vy * c, wz)
        count = max(1, min(MAX_SUBSTEPS, round(dt / self.model.opt.timestep)))
        mujoco.mj_step(self.model, self.data, nstep=count)
        c, s = math.cos(self.pose.yaw), math.sin(self.pose.yaw)
        vx, vy, wz = (
            float(self.data.qvel[self.model.jnt_dofadr[self.model.joint(n).id]])
            for n in ("x", "y", "yaw")
        )
        return vx * c + vy * s, -vx * s + vy * c, wz

    def rays(self, origin: Point, angles: list[float], limit: float) -> list[float]:
        """Trace horizontal rays at the lidar height against the world, not Georg.

        Args:
            origin: Map coordinates in metres.
            angles: World headings in radians.
            limit: Maximum range in metres.
        Returns:
            Distance in metres per ray, with infinity for misses.
        """
        directions = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(len(angles))))
        position = np.array([*origin, self.data.xpos[self.laser_body][2]])
        hits = np.zeros(len(angles), dtype=np.int32)
        distances = np.zeros(len(angles))
        mujoco.mj_multiRay(
            self.model, self.data, position, directions.ravel(), RAY_GROUPS, True, -1,
            hits, distances, None, len(angles), limit,
        )  # fmt: skip
        return np.where((distances >= 0) & (distances <= limit), distances, np.inf).tolist()

    def _touches_world(self, contact: mujoco.MjContact) -> bool:
        groups = {self.model.geom_group[contact.geom1], self.model.geom_group[contact.geom2]}
        return ROBOT_GROUP in groups and len(groups) == 2  # a vase on a table is not Georg
