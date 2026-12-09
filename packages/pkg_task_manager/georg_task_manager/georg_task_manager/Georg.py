"""Georg's ROS interfaces for the mission tasks: speech, gestures, navigation, vision, pose.

- Georg: action and service clients the tasks use, plus the shared mission state
"""

import math

from datatypes.srv import StartModel, StopModel
from georg_gesture_msgs.action import PibFaceFollowInterface, PibGesturesInterface
from georg_nav_msgs.action import DriveRoute, Navigate
from georg_speech_msgs.action import Listen, Speak
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener

from .interface import RobotState

MAP_POSE_PERIOD_S = 0.2
QUEUE_SIZE = 10


class Georg:
    """Clients for Georg's capabilities; tasks reach them as robot.<name>."""

    def __init__(self, node: Node) -> None:
        """Creates the clients on the task manager node.

        Args:
            node: Task manager node that owns the clients.
        """
        self.node = node
        self.state = RobotState()
        self.state.map_pose = None  # (x, y, yaw_deg) in map, None while unknown
        self.speak_client = ActionClient(node, Speak, "speech/speak")
        self.listen_client = ActionClient(node, Listen, "audio/listen")
        self.greet_action_client = ActionClient(
            node, PibGesturesInterface, "pib_gestures_interface"
        )
        self.face_follow_client = ActionClient(
            node, PibFaceFollowInterface, "face_follow_interface"
        )
        self.nav2_action_client = ActionClient(node, NavigateToPose, "navigate_to_pose")
        # old pkg_navigation servers, removed with it in P5
        self.navigate_room_action_client = ActionClient(node, Navigate, "nav/navigate_room_x")
        self.navigate_object_action_client = ActionClient(node, Navigate, "nav/navigate_object_x")
        self.drive_route_action_client = ActionClient(node, DriveRoute, "nav/drive_route")
        # pib-backend's object detection models (absolute: pib-backend's names)
        self.start_model_client = node.create_client(StartModel, "/start_model")
        self.stop_model_client = node.create_client(StopModel, "/stop_model")
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, node)
        node.create_timer(MAP_POSE_PERIOD_S, self.on_map_pose_timer)
        node.create_subscription(Odometry, "odom", self.on_odom, QUEUE_SIZE)

    def on_map_pose_timer(self) -> None:
        """Updates state.map_pose from TF map -> base_footprint; None without SLAM."""
        try:
            transform = self.tf_buffer.lookup_transform("map", "base_footprint", Time())
        except TransformException:
            self.state.map_pose = None
            return
        q = transform.transform.rotation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        position = transform.transform.translation
        self.state.map_pose = (position.x, position.y, math.degrees(yaw))

    def on_odom(self, msg: Odometry) -> None:
        """Keeps the odometry position and orientation in the state.

        Args:
            msg: Odometry of the base.
        """
        self.state.current_position = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        self.state.current_orientation = msg.pose.pose.orientation
