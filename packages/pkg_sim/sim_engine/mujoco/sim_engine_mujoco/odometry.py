"""Publish true and measured odometry, transforms and simulation time."""

import math
from random import Random

from builtin_interfaces.msg import Time
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster

from sim_worlds.pose import Pose, Velocity


def _transform(frames: tuple[str, str], pose: Pose, stamp: Time) -> TransformStamped:
    transform = TransformStamped()
    transform.header.stamp = stamp
    transform.header.frame_id, transform.child_frame_id = frames
    transform.transform.translation.x, transform.transform.translation.y = pose[:2]
    transform.transform.rotation.z = math.sin(pose.yaw / 2)
    transform.transform.rotation.w = math.cos(pose.yaw / 2)
    return transform


def _odometry(pose: Pose, velocity: Velocity, stamp: Time) -> Odometry:
    transform = _transform(("odom", "base_footprint"), pose, stamp)
    odom = Odometry(header=transform.header, child_frame_id=transform.child_frame_id)
    odom.pose.pose.position.x, odom.pose.pose.position.y = pose[:2]
    odom.pose.pose.orientation = transform.transform.rotation
    twist = odom.twist.twist
    twist.linear.x, twist.linear.y, twist.angular.z = velocity
    return odom


class OdometryPublisher:
    """Publish simulated truth and wheel measurements from the same physics tick."""

    def __init__(self, node: Node, rng: Random, start: Pose) -> None:
        """Create publishers and initialize dead reckoning.

        Args:
            node: Node that owns the ROS interfaces.
            rng: Seeded simulation random generator.
            start: Initial odometry pose.
        """
        self.pose = start
        self.rng = rng
        self.noise = node.declare_parameter("odom_noise", 0.0).value
        self.odom = [node.create_publisher(Odometry, topic, 10) for topic in ("odom", "odom/wheel")]
        self.truth = node.create_publisher(Odometry, "sim/ground_truth", 10)
        self.clock = (
            node.create_publisher(Clock, "/clock", 10)
            if node.declare_parameter("publish_clock", False).value
            else None
        )
        self.tf = TransformBroadcaster(node)
        self.static = StaticTransformBroadcaster(node)

    def publish(self, pose: Pose, velocity: Velocity, dt: float, stamp: Time) -> None:
        """Publish one timestamped physics sample.

        Args:
            pose: True map pose.
            velocity: True body-frame speed in m/s and rad/s.
            dt: Physics step in seconds.
            stamp: Current ROS time.
        """
        if self.clock:
            self.clock.publish(Clock(clock=stamp))
        self.truth.publish(_odometry(pose, velocity, stamp))
        if self.noise:
            velocity = tuple(v * (1 + self.rng.gauss(0, self.noise)) for v in velocity)
            self.pose = self.pose.advance(velocity, dt)
        else:
            self.pose = pose
        msg = _odometry(self.pose, velocity, stamp)
        for publisher in self.odom:
            publisher.publish(msg)
        self.tf.sendTransform(_transform(("odom", "base_footprint"), self.pose, stamp))

    def publish_mounts(self, mounts: list[Pose], stamp: Time) -> None:
        """Publish the fallback transforms when no robot description is running.

        Args:
            mounts: Sensor poses in base_link.
            stamp: Current ROS time.
        """
        transforms = [_transform(("base_footprint", "base_link"), Pose(0.0, 0.0, 0.0), stamp)]
        for index, mount in enumerate(mounts, start=1):
            transforms.append(_transform(("base_link", f"laser{index}_frame"), mount, stamp))
        self.static.sendTransform(transforms)
