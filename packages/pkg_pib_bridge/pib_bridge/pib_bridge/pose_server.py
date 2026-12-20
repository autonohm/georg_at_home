"""Action pib/pose: named pose -> pkg_safety gate -> /apply_joint_trajectory of pib-backend.

Only where the stack and pib-backend share a domain: on the robot and in the simulation, whose
engine answers /apply_joint_trajectory like pib-backend. Every angle is checked against the joint limits
before anything is sent; DRY RUN (only logs) unless `pose_enable` is set.

- PoseSettings: pose library, joint limits, enable flag and joint speed
- PoseServer: the action server, attached to the bridge node
- declare_pose_settings: reads the pose parameters and files of a node
"""

from dataclasses import dataclass
from pathlib import Path

import yaml
from datatypes.srv import ApplyJointTrajectory
from georg_gesture_msgs.action import PibPose
from rclpy.action import ActionServer, GoalResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node
from rclpy.task import Future
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from pib_bridge.backend import Backend, WaitResult, accept_cancel, cancel_requested, wait_for
from pib_bridge.core import check_limits, pose_angles, pose_steps, step_duration_s

SERVICE_WAIT_S = 3.0
JOINTS_TIMEOUT_S = 10.0


@dataclass(frozen=True)
class PoseSettings:
    """What the pose server needs besides the nodes."""

    library: dict  # pib_poses.yaml
    limits: dict  # pib_limits.yaml
    enable: bool  # False = dry run, nothing goes to the servos
    speed_rad_s: float  # assumed joint speed for the wait between steps


class PoseServer:
    """Serves pib/pose for the real servos, after the limit check."""

    def __init__(self, node: Node, backend: Backend, settings: PoseSettings) -> None:
        """Creates the action server on the bridge node.

        Args:
            node: Bridge node in the stack domain that offers the action.
            backend: Node in the pib-backend domain with the joint client.
            settings: Pose library, limits, enable flag and joint speed.
        """
        self.node = node
        self.backend = backend
        self.settings = settings
        self.server = ActionServer(
            node,
            PibPose,
            "pib/pose",
            execute_callback=self.on_pose,
            goal_callback=self.on_goal,
            cancel_callback=accept_cancel,
            callback_group=ReentrantCallbackGroup(),
        )
        mode = "ENABLED (real servos)" if settings.enable else "DRY RUN (pose_enable sends)"
        node.get_logger().info(f"pib/pose -> /apply_joint_trajectory: {mode}")

    def on_goal(self, goal: PibPose.Goal) -> GoalResponse:
        """Rejects unknown poses and poses with any angle outside the limits.

        Args:
            goal: Requested pose or sequence name.

        Returns:
            ACCEPT or REJECT.
        """
        steps = pose_steps(goal.pose, self.settings.library)
        if not steps:
            self.node.get_logger().warn(f"Unknown pose {goal.pose!r}")
            return GoalResponse.REJECT
        for step in steps:
            violations = check_limits(
                pose_angles(step, self.settings.library), self.settings.limits
            )
            if violations:
                self.node.get_logger().error(f"Pose {step} rejected: {'; '.join(violations)}")
                return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def on_pose(self, goal_handle: ServerGoalHandle) -> PibPose.Result:
        """Moves through the steps of the pose, waiting for each step to finish.

        Args:
            goal_handle: Accepted goal with the pose name.

        Returns:
            Result with success and a message.
        """
        name = goal_handle.request.pose
        last: dict[str, float] = {}
        for step in pose_steps(name, self.settings.library):
            angles = pose_angles(step, self.settings.library)
            goal_handle.publish_feedback(PibPose.Feedback(state=step))
            if not self.settings.enable:
                self.node.get_logger().info(f"DRY RUN pose {step}: {angles}")
                continue
            if not self._send(angles):
                goal_handle.abort()
                return PibPose.Result(message=f"pib-backend did not accept pose {step}")
            # nothing completes this future: wait the step duration unless canceled
            duration_s = step_duration_s(angles, last, self.settings.speed_rad_s)
            outcome = wait_for(Future(), self.node, duration_s, cancel_requested(goal_handle))
            if outcome is WaitResult.CANCELED:
                goal_handle.canceled()
                return PibPose.Result(message=f"Canceled at {step}")
            last.update(angles)
        goal_handle.succeed()
        done = "sent to the servos" if self.settings.enable else "checked (dry run, nothing sent)"
        return PibPose.Result(success=True, message=f"Pose {name} {done}")

    def _send(self, angles: dict[str, float]) -> bool:
        if not self.backend.joints.wait_for_service(timeout_sec=SERVICE_WAIT_S):
            self.node.get_logger().error("/apply_joint_trajectory of pib-backend not available")
            return False
        trajectory = JointTrajectory(joint_names=list(angles))
        trajectory.points = [JointTrajectoryPoint(positions=list(angles.values()))]
        request = ApplyJointTrajectory.Request(joint_trajectory=trajectory)
        future = self.backend.joints.call_async(request)
        if wait_for(future, self.node, JOINTS_TIMEOUT_S, lambda: False) is not WaitResult.DONE:
            return False
        return bool(future.result().successful)


def declare_pose_settings(node: Node) -> PoseSettings:
    """Declares the pose parameters of a node and reads the pose and limit files.

    Args:
        node: Bridge node with the parameters poses_file, limits_file, pose_enable and
            pose_speed_rad_s.

    Returns:
        The settings for PoseServer.
    """
    param = node.declare_parameter
    return PoseSettings(
        library=_read_yaml(param("poses_file", "/config/pib_poses.yaml").value),
        limits=_read_yaml(param("limits_file", "/config/pib_limits.yaml").value),
        enable=param("pose_enable", False).value,
        speed_rad_s=param("pose_speed_rad_s", 1.0).value,
    )


def _read_yaml(path: str) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
