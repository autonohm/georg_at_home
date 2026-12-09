"""Georg's ROS interfaces for the mission tasks: speech, gestures, navigation, safety, vision.

- Georg: action and service clients the tasks use, plus the shared mission state
- connect: creates them on the task manager node
- PoseTracker: keeps map pose (TF) and odometry in the mission state
"""

import math
from dataclasses import dataclass
from typing import Any

from datatypes.srv import StartModel, StopModel
from georg_gesture_msgs.action import PibFaceFollowInterface, PibGesturesInterface
from georg_perception_msgs.action import LocateObject
from georg_perception_msgs.srv import Detect, ListObjects
from georg_safety_msgs.srv import ConfirmMotion
from georg_speech_msgs.action import Listen, Speak
from nav2_msgs.action import NavigateToPose, Spin
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener

from .interface import RobotState

MAP_POSE_PERIOD_S = 0.2
QUEUE_SIZE = 10


@dataclass(frozen=True)
class Georg:
    """Clients for Georg's capabilities; tasks reach them as robot.<name>."""

    node: Node
    state: RobotState
    speak_client: ActionClient  # pkg_pib_bridge
    listen_client: ActionClient  # pkg_pib_bridge
    greet_action_client: ActionClient  # pkg_gestures
    face_follow_client: ActionClient  # pkg_gestures
    nav2_action_client: ActionClient  # pkg_nav2
    spin_client: ActionClient  # pkg_nav2 behavior server
    confirm_motion_client: Any  # pkg_safety
    detect_client: Any  # perception (pkg_sim; robot: P7)
    locate_client: ActionClient
    list_objects_client: Any  # pkg_perception object memory
    start_model_client: Any  # pib-backend camera models
    stop_model_client: Any
    pose_tracker: "PoseTracker"


class PoseTracker:
    """Writes state.map_pose (TF map -> base_footprint) and the odometry pose."""

    def __init__(self, node: Node, state: RobotState) -> None:
        """Subscribes to TF and odom.

        Args:
            node: Node that owns the subscriptions.
            state: Mission state to write.
        """
        self.state = state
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


def connect(node: Node) -> Georg:
    """Creates Georg's clients on the task manager node.

    Args:
        node: Task manager node that owns the clients.

    Returns:
        The interfaces with a fresh mission state.
    """
    state = RobotState()
    return Georg(
        node=node,
        state=state,
        speak_client=ActionClient(node, Speak, "speech/speak"),
        listen_client=ActionClient(node, Listen, "audio/listen"),
        greet_action_client=ActionClient(node, PibGesturesInterface, "pib_gestures_interface"),
        face_follow_client=ActionClient(node, PibFaceFollowInterface, "face_follow_interface"),
        nav2_action_client=ActionClient(node, NavigateToPose, "navigate_to_pose"),
        spin_client=ActionClient(node, Spin, "spin"),
        confirm_motion_client=node.create_client(ConfirmMotion, "safety/confirm_motion"),
        detect_client=node.create_client(Detect, "perception/detect"),
        locate_client=ActionClient(node, LocateObject, "perception/locate_object"),
        list_objects_client=node.create_client(ListObjects, "perception/list_objects"),
        # absolute: pib-backend's names
        start_model_client=node.create_client(StartModel, "/start_model"),
        stop_model_client=node.create_client(StopModel, "/stop_model"),
        pose_tracker=PoseTracker(node, state),
    )
