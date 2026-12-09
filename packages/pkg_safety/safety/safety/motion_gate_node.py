#!/usr/bin/env python3
"""Motion gate: every motion of the brain is confirmed here first and logged.

- MotionGate: service safety/confirm_motion, topic safety/motion_decisions
- main: entry point
"""

import rclpy
from georg_safety_msgs.msg import MotionDecision
from georg_safety_msgs.srv import ConfirmMotion
from rclpy.node import Node

from safety.core import decide_motion

NODE_NAME = "motion_gate"


class MotionGate(Node):
    """Answers motion requests and publishes each decision."""

    def __init__(self) -> None:
        super().__init__(NODE_NAME)
        self.auto_approve = self.declare_parameter("auto_approve", False).value
        self.allowed_frames = tuple(self.declare_parameter("allowed_frames", ["map"]).value)
        self.decisions = self.create_publisher(MotionDecision, "safety/motion_decisions", 10)
        self.create_service(ConfirmMotion, "safety/confirm_motion", self.on_confirm_motion)

    def on_confirm_motion(
        self, request: ConfirmMotion.Request, response: ConfirmMotion.Response
    ) -> ConfirmMotion.Response:
        """Decide one motion request, log and publish the decision.

        Args:
            request: Who asks, what moves and the goal pose.
            response: Filled with the decision.

        Returns:
            The filled response.
        """
        decision = decide_motion(
            self.auto_approve, request.goal.header.frame_id, self.allowed_frames
        )
        response.approved = decision.approved
        response.reason = decision.reason
        self.decisions.publish(
            MotionDecision(
                stamp=self.get_clock().now().to_msg(),
                requester=request.requester,
                description=request.description,
                goal=request.goal,
                approved=decision.approved,
                reason=decision.reason,
            )
        )
        verdict = "approved" if decision.approved else "refused"
        self.get_logger().info(
            f"{verdict}: {request.requester} '{request.description}' ({decision.reason})"
        )
        return response


def main() -> None:
    """Run the motion gate until shutdown."""
    rclpy.init()
    node = MotionGate()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
