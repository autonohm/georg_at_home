#!/usr/bin/env python3
"""ROS 2 node that limits acceleration and top speed of the drive command.

- Limits: acceleration, speed and timing parameters
- TwistLimiter: steers its output towards the latest command at a fixed rate, brakes to zero
  when the input goes silent, sends zeros for hold_zeros_s after the last motion, then stays
  silent and switches the motors on again when motion resumes (not after a manual disable)
- main: starts the node
"""

from dataclasses import dataclass

from edu_robot.msg import Mode, RobotStatusReport
from edu_robot.srv import SetMode
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time

from drive.core import (
    ZERO,
    MotorGuard,
    Velocity,
    effective_target,
    keep_publishing,
    limit_velocity,
)
from drive.spin import spin_until_shutdown
from drive.twist import to_twist, to_velocity

NODE_NAME = "twist_limiter"
INPUT_TOPIC = "twist_limiter/in"  # remapped by the launch file
OUTPUT_TOPIC = "twist_limiter/out"
SET_MODE_SERVICE = "set_mode"  # EduArt driver; switches the motors on
STATUS_TOPIC = "status_report"  # EduArt driver; reports whether the motors are on
MOTORS_ON = (Mode.REMOTE_CONTROLLED, Mode.AUTONOMOUS)
QUEUE_SIZE = 10
AXES = ("linear.x", "linear.y", "linear.z", "angular.x", "angular.y", "angular.z")
NS_PER_S = 1e9


@dataclass(frozen=True)
class Limits:
    """Parameters of the limiter.

    Attributes:
        max_steps: Largest change per step for each axis (acceleration / rate).
        maximums: Largest absolute velocity for each axis.
        input_timeout_s: Input silence after which the output brakes to zero, in seconds.
        hold_s: How long zeros are sent after the last motion, in seconds.
    """

    max_steps: Velocity
    maximums: Velocity
    input_timeout_s: float
    hold_s: float


class TwistLimiter(Node):
    """Connects core.limit_velocity to ROS topics; defaults are overridden by params.yaml."""

    def __init__(self) -> None:
        """Reads parameters and creates publisher, subscribers, service client and timer."""
        super().__init__(NODE_NAME)
        rate_hz = self.declare_parameter("publisher_hz", 20.0).value
        linear_step = self.declare_parameter("acceleration_limit_linear", 1.5).value / rate_hz
        angular_step = self.declare_parameter("acceleration_limit_angular", 1.5).value / rate_hz
        self.limits = Limits(
            max_steps=(linear_step,) * 3 + (angular_step,) * 3,
            maximums=tuple(self.declare_parameter(f"maximum.{a}", 1.0).value for a in AXES),
            input_timeout_s=self.declare_parameter("input_timeout_s", 0.3).value,
            hold_s=self.declare_parameter("hold_zeros_s", 10.0).value,
        )
        self.target = ZERO
        self.output = ZERO
        self.last_input = self.last_motion = self.get_clock().now()
        self.guard = MotorGuard()
        self.publisher = self.create_publisher(Twist, OUTPUT_TOPIC, QUEUE_SIZE)
        self.set_mode = self.create_client(SetMode, SET_MODE_SERVICE)
        # best effort accepts reliable and best-effort senders
        self.create_subscription(Twist, INPUT_TOPIC, self.on_command, qos_profile_sensor_data)
        self.create_subscription(
            RobotStatusReport, STATUS_TOPIC, self.on_status, qos_profile_sensor_data
        )
        self.create_timer(1.0 / rate_hz, self.on_tick)

    def on_command(self, msg: Twist) -> None:
        """Stores the latest command.

        Args:
            msg: Velocity command from twist_mux.
        """
        self.target = to_velocity(msg)
        self.last_input = self.get_clock().now()

    def on_status(self, msg: RobotStatusReport) -> None:
        """Passes the motor state of the driver to the guard.

        Args:
            msg: Status report of the EduArt driver (robot only).
        """
        self.guard.on_status(msg.robot_state.mode.mode in MOTORS_ON)

    def on_tick(self) -> None:
        """Takes one limited step towards the command and publishes it while needed."""
        now = self.get_clock().now()
        silent_s = _seconds(now, self.last_input)
        if silent_s > self.limits.input_timeout_s and self.target != ZERO:
            self.get_logger().warn("No input for input_timeout_s – braking to zero", once=True)
        self.target = effective_target(self.target, silent_s, self.limits.input_timeout_s)
        self.output = limit_velocity(
            self.output, self.target, self.limits.max_steps, self.limits.maximums
        )
        if self.output != ZERO:
            self.last_motion = now
        if not keep_publishing(self.output, _seconds(now, self.last_motion), self.limits.hold_s):
            self.guard.on_silent()
            return
        if self.guard.on_send():
            self._enable_motors()
        self.publisher.publish(to_twist(self.output))

    def _enable_motors(self) -> None:
        # the driver switches the motors off after 1 s without a command
        if not self.set_mode.service_is_ready():
            return  # no motor driver, e.g. in the sim
        self.get_logger().info("Motion resumes – enabling the motors")
        self.set_mode.call_async(SetMode.Request(mode=Mode(mode=Mode.REMOTE_CONTROLLED)))


def _seconds(now: Time, since: Time) -> float:
    return (now - since).nanoseconds / NS_PER_S


def main() -> None:
    """Starts the node."""
    spin_until_shutdown(TwistLimiter)


if __name__ == "__main__":
    main()
