#!/usr/bin/env python3
"""Simulate pib motor states, trajectory feedback and named poses."""

import json
import math
from collections.abc import Iterable
from functools import partial
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from datatypes.srv import ApplyJointTrajectory
from georg_gesture_msgs.action import PibPose
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.task import Future
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from pib_model.mapping import MotorMapping
from pib_model.spin import spin_node

PERIOD_S = 0.1
POSE_TIMEOUT_S = 10.0
POSE_TOLERANCE_CENTIDEG = 50.0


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
        self.pose_server = ActionServer(
            self,
            PibPose,
            "pib/pose",
            execute_callback=self._on_pose,
            goal_callback=self._on_pose_goal,
            cancel_callback=lambda _goal: CancelResponse.ACCEPT,
        )
        self.create_timer(PERIOD_S, self._step)

    def _on_pose_goal(self, goal: PibPose.Goal) -> GoalResponse:
        if not self._pose_steps(goal.pose):
            self.get_logger().warn(f"Unknown pose {goal.pose!r}")
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    async def _on_pose(self, goal: ServerGoalHandle) -> PibPose.Result:
        for step in self._pose_steps(goal.request.pose):
            self._set_targets(self.pose_library.get("poses", {}).get(step, {}).items())
            goal.publish_feedback(PibPose.Feedback(state=step))
            if not await self._wait_for_pose(goal):
                return self._stop_pose(goal, step)
        goal.succeed()
        return PibPose.Result(success=True, message=f"Pose {goal.request.pose} reached")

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

    def _pose_steps(self, name: str) -> list[str]:
        if name in self.pose_library.get("sequences", {}):
            return self.pose_library["sequences"][name]
        return [name] if name in self.pose_library.get("poses", {}) else []

    async def _wait_for_pose(self, goal: ServerGoalHandle) -> bool:
        clock = self.get_clock()
        deadline = clock.now() + Duration(seconds=POSE_TIMEOUT_S)
        while not goal.is_cancel_requested and clock.now() < deadline:
            if all(
                abs(target - self.position[name]) < POSE_TOLERANCE_CENTIDEG
                for name, target in self.target.items()
            ):
                return True
            elapsed = Future()
            timer = self.create_timer(PERIOD_S, partial(elapsed.set_result, True))
            await elapsed
            self.destroy_timer(timer)
        return False

    def _stop_pose(self, goal: ServerGoalHandle, step: str) -> PibPose.Result:
        self.target.update(self.position)
        if goal.is_cancel_requested:
            goal.canceled()
            return PibPose.Result(success=False, message=f"Canceled at {step}")
        goal.abort()
        return PibPose.Result(success=False, message=f"Timed out at {step}")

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
