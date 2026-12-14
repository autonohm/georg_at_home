#!/usr/bin/env python3
"""ROS 2 node that passes joystick commands on, except repeated zeros.

- JoyIdleFilter: a resting joystick sends zeros at 20 Hz with priority 100 in
  twist_mux; dropping the repeats lets Nav2 through
- main: starts the node
"""

from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from drive.core import ZERO, should_forward
from drive.spin import spin_until_shutdown
from drive.twist import to_velocity

NODE_NAME = "joy_idle_filter"
INPUT_TOPIC = "joy_idle_filter/in"  # remapped by the launch file
OUTPUT_TOPIC = "joy_idle_filter/out"
QUEUE_SIZE = 10


class JoyIdleFilter(Node):
    """Connects core.should_forward to ROS topics."""

    def __init__(self) -> None:
        """Creates publisher and subscriber."""
        super().__init__(NODE_NAME)
        self.last = ZERO
        self.publisher = self.create_publisher(Twist, OUTPUT_TOPIC, QUEUE_SIZE)
        # remote_control sends best effort
        self.create_subscription(Twist, INPUT_TOPIC, self.on_command, qos_profile_sensor_data)

    def on_command(self, msg: Twist) -> None:
        """Passes the command on unless it repeats a zero.

        Args:
            msg: Velocity command from remote_control.
        """
        velocity = to_velocity(msg)
        if not should_forward(self.last, velocity):
            return
        self.publisher.publish(msg)
        self.last = velocity


def main() -> None:
    """Starts the node."""
    spin_until_shutdown(JoyIdleFilter)


if __name__ == "__main__":
    main()
