"""Operator of the running sim for check_physics: puts Georg and objects, drives, moves pib.

- Probe: sim/objects, joint_states and the chest camera in; pose, drive and object requests out
"""

import math
from collections.abc import Callable

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from georg_gesture_msgs.action import PibPose
from georg_sim_msgs.srv import SetObject
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, JointState
from vision_msgs.msg import Detection3DArray

CHEST = "chest_camera/color/image_raw/compressed"
WAIT_S = 30.0
DRIVE_PERIOD_S = 0.05  # 20 Hz like the joystick


class Probe(Node):
    """Talks to the running sim like an operator in Lichtblick."""

    def __init__(self) -> None:
        super().__init__("check_physics")
        self.objects: dict = {}
        self.joints: dict[str, float] = {}
        self.picture: bytes = b""
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.pose_pub = self.create_publisher(PoseWithCovarianceStamped, "sim/set_pose", 10)
        self.drive_pub = self.create_publisher(Twist, "cmd_vel/teleop", 10)
        self.create_subscription(Detection3DArray, "sim/objects", self.on_objects, latched)
        self.create_subscription(JointState, "joint_states", self.on_joints, 10)
        self.create_subscription(CompressedImage, CHEST, self.on_picture, qos_profile_sensor_data)
        self.set_object = self.create_client(SetObject, "sim/set_object")
        self.pose_action = ActionClient(self, PibPose, "pib/pose")

    def on_objects(self, msg: Detection3DArray) -> None:
        """Keep the objects by name.

        Args:
            msg: All objects with their simulated pose.
        """
        self.objects = {d.id: d.bbox.center for d in msg.detections}

    def on_joints(self, msg: JointState) -> None:
        """Keep the measured motor angles.

        Args:
            msg: Motor names and angles in centidegrees (pib-backend).
        """
        self.joints.update(zip(msg.name, msg.position))

    def on_picture(self, msg: CompressedImage) -> None:
        """Keep the last chest picture.

        Args:
            msg: JPEG of the chest camera.
        """
        self.picture = bytes(msg.data)

    def wait(self, done: Callable[[], bool], seconds: float = WAIT_S) -> bool:
        """Spin until a condition holds or the time is up.

        Args:
            done: Condition.
            seconds: Longest wait in seconds.
        Returns:
            Whether the condition holds.
        """
        end = self.get_clock().now().nanoseconds + seconds * 1e9
        while not done() and self.get_clock().now().nanoseconds < end:
            rclpy.spin_once(self, timeout_sec=0.05)
        return done()

    def call(self, future: rclpy.task.Future) -> object:
        """Wait for a service or action answer.

        Args:
            future: Pending answer.
        Returns:
            The answer, None after the timeout.
        """
        self.wait(future.done)
        return future.result()

    def pose(self, name: str) -> bool:
        """Move pib to a named pose via pib/pose.

        Args:
            name: Pose of pib_poses.yaml.
        Returns:
            Whether the pose action succeeded.
        """
        self.pose_action.wait_for_server(timeout_sec=WAIT_S)
        handle = self.call(self.pose_action.send_goal_async(PibPose.Goal(pose=name)))
        return bool(
            handle and handle.accepted and self.call(handle.get_result_async()).result.success
        )

    def place_georg(self, pose: tuple[float, float, float]) -> None:
        """Put Georg somewhere (sim/set_pose).

        Args:
            pose: x, y [m] and yaw [rad] in the map.
        """
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = "map"
        msg.pose.pose.position.x, msg.pose.pose.position.y = pose[:2]
        msg.pose.pose.orientation.z, msg.pose.pose.orientation.w = (math.sin(pose[2] / 2),
                                                                    math.cos(pose[2] / 2))  # fmt: skip
        self.pose_pub.publish(msg)
        self.wait(lambda: False, 2.0)

    def put(self, name: str, furniture: str, offset_m: tuple[float, float]) -> bool:
        """Stand an object on a piece of furniture (sim/set_object).

        Args:
            name: Object name; its class is the name without the number.
            furniture: Furniture name of the map.
            offset_m: x, y from the centre of the furniture in metres.
        Returns:
            Whether the sim accepted it.
        """
        request = SetObject.Request(name=name, class_id=name.rsplit("_", 1)[0], on=furniture)
        request.position.x, request.position.y = offset_m
        self.set_object.wait_for_service(timeout_sec=WAIT_S)
        response = self.call(self.set_object.call_async(request))
        return bool(response and response.success)

    def turn(self, rate_rad_s: float, seconds: float) -> None:
        """Turn on the spot through the joystick input of the drive chain.

        Args:
            rate_rad_s: Turn rate, positive to the left.
            seconds: How long.
        """
        end = self.get_clock().now().nanoseconds + seconds * 1e9
        while self.get_clock().now().nanoseconds < end:
            twist = Twist()
            twist.angular.z = rate_rad_s
            self.drive_pub.publish(twist)
            self.wait(lambda: False, DRIVE_PERIOD_S)
        self.wait(lambda: False, 3.0)  # the drive brakes, the vase comes to rest
