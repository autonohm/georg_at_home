#!/usr/bin/env python3
"""Run the ROS simulator with the whole Georg in MuJoCo: drive, lidars and pib's motors.

- GeorgMuJoCo: Sim2D's interfaces on MuJoCoWorld, plus the motor interfaces of pib-backend
  (service apply_joint_trajectory, joint_states in centidegrees), so fake_pib_motors is not needed
"""

import json
from functools import cached_property
from pathlib import Path

import yaml
from datatypes.srv import ApplyJointTrajectory
from sensor_msgs.msg import JointState

import mujoco
from pib_model.mapping import MotorMapping
from sim_engine_mujoco.mujoco_world import MuJoCoWorld
from sim_engine_mujoco.robot_mjcf import motor_limits, robot_spec
from sim_engine_mujoco.sim2d_node import Sim2D
from sim_worlds.mjcf import world_mjcf
from sim_worlds.node import run_node
from sim_worlds.pose import Pose
from sim_worlds.world import World


class GeorgMuJoCo(Sim2D):
    """Simulate Georg's base, lidars and pib motors in MuJoCo."""

    def __init__(self) -> None:
        """Start the simulator, then the motor service and joint_states publisher."""
        super().__init__()
        self.joint_pub = self.create_publisher(JointState, "joint_states", 10)
        self.create_service(ApplyJointTrajectory, "apply_joint_trajectory", self.on_apply)
        self.create_timer(1.0 / self.declare_parameter("joint_states_hz", 10.0).value, self._joints)

    @cached_property
    def robot(self) -> dict:
        """Read the robot model once (Sim2D builds the base before __init__ continues).

        Returns:
            urdf path, parsed mapping, motor limits and the start posture in motor radians.
        """
        folder = Path(self.declare_parameter("robot_model_dir", "/root/georg_robot_model").value)
        mapping = json.loads((folder / "mapping.json").read_text(encoding="utf-8"))
        limits = yaml.safe_load((folder / "pib_limits.yaml").read_text(encoding="utf-8"))
        poses = yaml.safe_load((folder / "pib_poses.yaml").read_text(encoding="utf-8"))["poses"]
        motors = MotorMapping(mapping)
        return {
            "urdf": str(folder / "georg_physics.urdf"),
            "mapping": mapping,
            "motors": motors,
            "limits": motor_limits(limits, motors.motor_names),
            # start in the drive pose like the fake motors: never with arms out (1.27 m wide)
            "posture": poses[self.declare_parameter("start_pose", "fahren").value],
        }

    def on_apply(
        self, request: ApplyJointTrajectory.Request, response: ApplyJointTrajectory.Response
    ) -> ApplyJointTrajectory.Response:
        """Command the last point of a trajectory, rejected as a whole for unknown motors.

        Args:
            request: Motor names and angles in radians (pib-backend's interface).
            response: Filled with successful.
        Returns:
            The response.
        """
        trajectory = request.joint_trajectory
        response.successful = False
        if trajectory.points:
            targets = zip(trajectory.joint_names, trajectory.points[-1].positions)
            unknown = self.base.set_motors(targets)
            response.successful = not unknown
            if unknown:
                self.get_logger().warn(f"Trajectory rejected, unknown motors: {unknown}")
        return response

    def _make_base(self, world: World, start: Pose) -> MuJoCoWorld:
        robot = self.robot
        scene = mujoco.MjSpec.from_string(world_mjcf(world))
        spec = robot_spec(robot["urdf"], robot["mapping"], robot["limits"])
        base = MuJoCoWorld(spec, scene, start, robot["motors"])
        base.hold(robot["posture"])
        return base

    def _reset_base(self) -> None:
        self.base.reset()

    def _joints(self) -> None:
        angles = self.base.motor_centideg()
        message = JointState(name=list(angles), position=list(angles.values()))
        message.header.stamp = self.get_clock().now().to_msg()
        self.joint_pub.publish(message)


def main() -> None:
    """Start the MuJoCo simulator with the whole Georg."""
    run_node(GeorgMuJoCo)


if __name__ == "__main__":
    main()
