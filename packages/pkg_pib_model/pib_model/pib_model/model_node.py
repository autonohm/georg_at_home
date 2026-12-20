#!/usr/bin/env python3
"""Publish joint angles and the combined URDF for the movable pib model."""

import json
import math
from pathlib import Path
from xml.etree.ElementTree import ParseError

from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import TransformStamped
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import JointState
from std_msgs.msg import String
from tf2_ros import StaticTransformBroadcaster

from pib_model.description import Mount, combine
from pib_model.mapping import MotorMapping, MotorPositions
from pib_model.spin import spin_node

LATCHED = QoSProfile(
    depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE
)
JOINT_PERIOD_S = 0.1


class PibModelNode(Node):
    """Bridge motor positions and Georg's URDF to the visualised model."""

    def __init__(self) -> None:
        """Load the model and create publishers, subscribers and joint timer."""
        super().__init__("pib_model")
        model_dir = self.declare_parameter("model_dir", "").value
        share = Path(get_package_share_directory("pib_model"))
        model = Path(model_dir) if model_dir else share / "model"
        self.mount = self._read_mount()
        camera = self._read_camera()
        self.hide_mesh = self.declare_parameter("hide_mesh", "pib_4S.stl").value
        mapping = MotorMapping(json.loads((model / "mapping.json").read_text(encoding="utf-8")))
        self.pib_urdf = (model / "pib.urdf").read_text(encoding="utf-8")
        self.motors = MotorPositions(mapping)

        self.joint_pub = self.create_publisher(JointState, "pib/joint_states", 10)
        self.full_pub = self.create_publisher(String, "georg_full/robot_description", LATCHED)
        self.static_tf = StaticTransformBroadcaster(self)
        self.create_subscription(JointState, "joint_states", self._on_motor_states, 10)
        self.create_subscription(String, "robot_description", self._on_georg, LATCHED)
        self.static_tf.sendTransform([self._static(self.mount), self._static(camera)])
        self.create_timer(JOINT_PERIOD_S, self._publish_joints)

    def _on_motor_states(self, message: JointState) -> None:
        self.motors.update(message.name, message.position)

    def _on_georg(self, message: String) -> None:
        try:
            description = combine(message.data, self.pib_urdf, self.mount, self.hide_mesh)
        except (ParseError, ValueError) as error:
            self.get_logger().error(f"Cannot combine robot descriptions: {error}")
            return
        self.full_pub.publish(String(data=description))

    def _publish_joints(self) -> None:
        positions = self.motors.joint_positions()
        # before the first motor message the pose is unknown: TF of pib would show a guess
        if positions is None:
            return
        message = JointState()
        message.header.stamp = self.get_clock().now().to_msg()
        message.name = list(positions)
        message.position = list(positions.values())
        self.joint_pub.publish(message)

    def _read_mount(self) -> Mount:
        param = self.declare_parameter
        return Mount(
            parent=param("waist_link", "pib_waist_link").value,
            xyz=tuple(param("mount_xyz", [0.103, 0.065, 0.613]).value),
            rpy=tuple(param("mount_rpy", [0.0, 0.0, math.pi / 2]).value),
        )

    def _read_camera(self) -> Mount:
        param = self.declare_parameter
        return Mount(
            parent=param("camera_link", "a81_motor_shaft").value,
            child=param("camera_frame", "oak_rgb_camera_optical_frame").value,
            xyz=tuple(param("camera_xyz", [0.0415, -0.0504, 0.0796]).value),
            rpy=tuple(param("camera_rpy", [-math.pi / 2, 0.0, -math.pi]).value),
        )

    def _static(self, mount: Mount) -> TransformStamped:
        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = mount.parent
        transform.child_frame_id = mount.child
        translation = transform.transform.translation
        translation.x, translation.y, translation.z = mount.xyz
        rotation = transform.transform.rotation
        rotation.x, rotation.y, rotation.z, rotation.w = _quaternion(*mount.rpy)
        return transform


def _quaternion(roll: float, pitch: float, yaw: float) -> tuple[float, float, float, float]:
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    return (
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy,
        cr * cp * cy + sr * sp * sy,
    )


def main() -> None:
    """Run the model node until ROS shuts down."""
    spin_node(PibModelNode)


if __name__ == "__main__":
    main()
