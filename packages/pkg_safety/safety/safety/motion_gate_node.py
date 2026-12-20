#!/usr/bin/env python3
"""Motion gate: Georg moves only while the operator holds enable (sim: always), and says why not.

- MotionGate: one rule for the base and the joints, input safety/operator_enable (dead-man)
  base: also needs the heartbeats of task manager and mission runner;
  safety/velocity_lock for twist_mux; Nav2 commands while locked cancel its goals
  joints: safety/apply_joint_trajectory forwards to /apply_joint_trajectory only when allowed
  every refusal: safety/motion_decisions
- main: entry point
"""

import rclpy
from action_msgs.srv import CancelGoal
from datatypes.srv import ApplyJointTrajectory
from geometry_msgs.msg import Twist
from georg_safety_msgs.msg import MotionDecision
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.node import Node
from std_msgs.msg import Bool, Empty

from safety.core import Decision, base_allowed, motion_allowed, moving, operator_enabled, silent

NODE_NAME = "motion_gate"
LOCK_PERIOD_S = 0.1  # twist_mux lock timeout is 0.5 s (pkg_drive)


class MotionGate(Node):
    """Locks base and joints unless motion is allowed; refusals are published once each."""

    def __init__(self) -> None:
        super().__init__(NODE_NAME)
        self.auto_approve = self.declare_parameter("auto_approve", False).value
        self.enable_timeout_s = self.declare_parameter("enable_timeout_s", 0.5).value
        actions = self.declare_parameter("nav2_actions", ["navigate_to_pose", "spin"]).value
        beats = self.declare_parameter("heartbeats", [""]).value
        self.heartbeat_timeout_s = self.declare_parameter("heartbeat_timeout_s", 0.5).value
        self.last_enable_s: float | None = None
        self.last_beats_s: dict[str, float | None] = {topic: None for topic in beats if topic}
        self.base_refused = False
        self.decisions = self.create_publisher(MotionDecision, "safety/motion_decisions", 10)
        self.lock = self.create_publisher(Bool, "safety/velocity_lock", 10)
        self.cancel_clients = [
            self.create_client(CancelGoal, f"{name}/_action/cancel_goal") for name in actions
        ]
        # absolute: pib-backend's name (sim: the engine's motors). Own callback group: the
        # forwarding service awaits this client, which in the same group would never answer
        self.motors = self.create_client(
            ApplyJointTrajectory,
            "/apply_joint_trajectory",
            callback_group=MutuallyExclusiveCallbackGroup(),
        )
        self.create_subscription(Bool, "safety/operator_enable", self.on_operator_enable, 10)
        self.create_subscription(Twist, "cmd_vel/nav", self.on_nav_command, 10)
        for topic in self.last_beats_s:
            self.create_subscription(
                Empty, topic, lambda _msg, topic=topic: self.on_heartbeat(topic), 10
            )
        self.create_service(
            ApplyJointTrajectory, "safety/apply_joint_trajectory", self.on_apply_joint_trajectory
        )
        self.create_timer(LOCK_PERIOD_S, self.on_lock_timer)

    def on_operator_enable(self, msg: Bool) -> None:
        """Remember when the operator last held the dead-man input.

        Args:
            msg: True while held; False releases at once.
        """
        self.last_enable_s = self._now_s() if msg.data else None

    def on_heartbeat(self, topic: str) -> None:
        """Remember that a commander of the base is alive.

        Args:
            topic: Heartbeat topic of the task manager or the mission runner.
        """
        self.last_beats_s[topic] = self._now_s()

    def on_lock_timer(self) -> None:
        """Lock Nav2 in twist_mux unless the base may move; silence locks it too."""
        allowed = self._base_decision().allowed
        self.base_refused = self.base_refused and not allowed
        self.lock.publish(Bool(data=not allowed))

    def on_nav_command(self, msg: Twist) -> None:
        """Nav2 wants to move while locked: cancel its goals so the caller fails at once.

        Args:
            msg: Velocity command of Nav2 (before twist_mux).
        """
        decision = self._base_decision()
        if decision.allowed or self.base_refused:
            return
        if not moving(msg.linear.x, msg.linear.y, msg.angular.z):
            return
        self.base_refused = True
        for client in self.cancel_clients:
            if client.service_is_ready():
                client.call_async(CancelGoal.Request())  # empty goal info = all goals
        self._report("nav2", "drive", decision)

    async def on_apply_joint_trajectory(
        self, request: ApplyJointTrajectory.Request, response: ApplyJointTrajectory.Response
    ) -> ApplyJointTrajectory.Response:
        """Forward one trajectory if motion is allowed; refuse it otherwise.

        Args:
            request: The trajectory for pib-backend.
            response: Stays successful=false when refused or unanswered.

        Returns:
            pib-backend's response, or the refusal.
        """
        decision = self._decision()
        if not decision.allowed:
            self._report("joints", ", ".join(request.joint_trajectory.joint_names), decision)
            return response
        if not self.motors.service_is_ready():
            self.get_logger().error("/apply_joint_trajectory is not available")
            return response
        reply = await self.motors.call_async(request)
        return reply if reply is not None else response

    def _decision(self) -> Decision:
        enabled = operator_enabled(self.last_enable_s, self._now_s(), self.enable_timeout_s)
        return motion_allowed(self.auto_approve, enabled)

    def _base_decision(self) -> Decision:
        beats = silent(self.last_beats_s, self._now_s(), self.heartbeat_timeout_s)
        return base_allowed(self._decision(), beats)

    def _report(self, requester: str, description: str, decision: Decision) -> None:
        self.decisions.publish(
            MotionDecision(
                stamp=self.get_clock().now().to_msg(),
                requester=requester,
                description=description,
                approved=decision.allowed,
                reason=decision.reason,
            )
        )
        self.get_logger().warning(f"refused {requester} '{description}': {decision.reason}")

    def _now_s(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9


def main() -> None:
    """Run the motion gate until shutdown."""
    rclpy.init()
    node = MotionGate()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # lock at once instead of waiting for the 0.5 s twist_mux timeout
        node.lock.publish(Bool(data=True))
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
