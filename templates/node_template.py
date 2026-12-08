#!/usr/bin/env python3
"""ROS 2 node that publishes which hand Georg should use for a grasp.

- GraspHandSelector: subscribes to object positions, publishes the hand
- main: starts the node
"""

import rclpy
from geometry_msgs.msg import Point
from rclpy.node import Node
from std_msgs.msg import String

from examples.core import choose_hand  # Replace examples with your package name.

NODE_NAME = "grasp_hand_selector"
INPUT_TOPIC = "object_position"  # relative: the launch file sets the namespace
OUTPUT_TOPIC = "grasp_hand"
QUEUE_SIZE = 10
LOG_THROTTLE_S = 2.0
DEFAULT_MAX_REACH_M = 0.6  # overridden by config/params.yaml


class GraspHandSelector(Node):
    """Connects core.choose_hand to ROS topics."""

    def __init__(self) -> None:
        """Reads parameters and creates subscriber and publisher."""
        super().__init__(NODE_NAME)
        self.max_reach_m = self.declare_parameter("max_reach_m", DEFAULT_MAX_REACH_M).value
        self.publisher = self.create_publisher(String, OUTPUT_TOPIC, QUEUE_SIZE)
        self.create_subscription(Point, INPUT_TOPIC, self.on_object_position, QUEUE_SIZE)

    def on_object_position(self, msg: Point) -> None:
        """Chooses the hand for the received position and publishes it.

        Args:
            msg: Object position in the robot frame, in metres.
        """
        choice = choose_hand(msg.x, msg.y, msg.z, self.max_reach_m)
        if choice is None:
            self.get_logger().warn("Object out of reach", throttle_duration_sec=LOG_THROTTLE_S)
            return
        self.publisher.publish(String(data=choice.hand.value))


def main() -> None:
    """Starts the node and shuts it down cleanly on Ctrl+C."""
    rclpy.init()
    node = GraspHandSelector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
