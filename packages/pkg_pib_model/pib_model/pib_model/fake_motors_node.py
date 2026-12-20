#!/usr/bin/env python3
"""Simulate pib motor states and trajectory feedback; named poses come from pkg_pib_bridge."""

import json
import math
from collections.abc import Iterable
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from datatypes.srv import ApplyJointTrajectory
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from pib_model.mapping import MotorMapping
from pib_model.spin import spin_node

PERIOD_S = 0.1


class FakeMotors(Node):
    """Advance simulated motor positions toward requested targets."""

    def __init__(self) -> None:
        """Load the motor mapping and pose definitions, then create ROS interfaces."""
        super().__init__("fake_pib_motors")
        share = Path(get_package_share_directory("pib_model"))
        model_dir = self.declare_parameter("model_dir", "").value
        model = Path(model_dir) if model_dir else share / "model"
        poses_file = self.declare_parameter("poses_file", "").value
        poses = Path(poses_file) if poses_file else share / "config/pib_poses.yaml"
        self.max_step = self.declare_parameter("max_speed_deg_s", 90.0).value * 100.0 * PERIOD_S
        self.pose_library = yaml.safe_load(poses.read_text(encoding="utf-8")) or {}
        mapping = MotorMapping(json.loads((model / "mapping.json").read_text(encoding="utf-8")))
        start_pose = self.declare_parameter("start_pose", "fahren").value
        self.target = dict.fromkeys(mapping.motor_names, 0.0)
        # start already in the pose, so the sim never begins with arms out (1.27 m wide)
        self._set_targets(self.pose_library["poses"][start_pose].items())
        self.position = self.target.copy()
        self.state_pub = self.create_publisher(JointState, "joint_states", 10)
        self.feedback_pub = self.create_publisher(JointTrajectory, "joint_trajectory", 10)
        self.create_subscription(JointTrajectory, "fake_motors/command", self._on_command, 10)
        self.create_service(ApplyJointTrajectory, "apply_joint_trajectory", self._on_apply)
        self.create_timer(PERIOD_S, self._step)

    def _on_command(self, message: JointTrajectory) -> None:
        self._set_trajectory(message)

    def _on_apply(
        self, request: ApplyJointTrajectory.Request, response: ApplyJointTrajectory.Response
    ) -> ApplyJointTrajectory.Response:
        response.successful = self._set_trajectory(request.joint_trajectory)
        return response

    def _step(self) -> None:
        stamp = self.get_clock().now().to_msg()
        for name, target in self.target.items():
            previous = self.position[name]
            delta = target - previous
            if abs(delta) > 1e-6:
                self.position[name] += max(-self.max_step, min(self.max_step, delta))
                feedback = JointTrajectory(joint_names=[name])
                feedback.header.stamp = stamp
                feedback.points = [
                    JointTrajectoryPoint(positions=[math.radians(self.position[name] / 100.0)])
                ]
                self.feedback_pub.publish(feedback)
        state = JointState(name=list(self.position), position=list(self.position.values()))
        state.header.stamp = stamp
        self.state_pub.publish(state)

    def _set_trajectory(self, trajectory: JointTrajectory) -> bool:
        if not trajectory.points:
            return False
        return self._set_targets(zip(trajectory.joint_names, trajectory.points[-1].positions))

    def _set_targets(self, targets: Iterable[tuple[str, float]]) -> bool:
        unknown = []
        for name, radians in targets:
            if name in self.target:
                self.target[name] = math.degrees(float(radians)) * 100.0
            else:
                unknown.append(name)
        if unknown:
            self.get_logger().warn(f"Unknown motors ignored: {unknown}")
        return not unknown


def main() -> None:
    """Run the fake motor node until ROS shuts down."""
    spin_node(FakeMotors)


if __name__ == "__main__":
    main()
