from rclpy.node import Node
from rclpy.action import ActionClient
from std_msgs.msg import String
from std_msgs.msg import Bool
from georg_gesture_msgs.action import PibGesturesInterface
from georg_gesture_msgs.action import PibFaceFollowInterface
from datatypes.srv import PlayAudioFromSpeech
from datatypes.srv import StartModel    #Object Detection Models
from datatypes.srv import StopModel     #Object Detection Models
from datatypes.action import RecordAudio
from georg_nav_msgs.action import Navigate, DriveRoute
from nav2_msgs.action import NavigateToPose
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener, TransformException
import math
from std_msgs.msg import String as StringMsg
from .interface import RobotState
from nav_msgs.msg import Odometry

class Georg:

    def __init__(self, node: Node):

        self.node = node

        self.state = RobotState()

        self.taskmanager_current_task_pub = (
            node.create_publisher(
                String,
                "task/current_task",
                10
            )
        )

        # Voice

        self.speak_service_client = node.create_client(
            PlayAudioFromSpeech,
            "/play_audio_from_speech"
        )

        self.audio_say_pub = node.create_publisher(
            StringMsg,
            "audio/say",
            10
        )
        
        self.listen_action_client = ActionClient(
            node,
            RecordAudio,
            "/record_audio"
        )

        # Move

        self.greet_action_client = ActionClient(
            node,
            PibGesturesInterface,
            "pib_gestures_interface"
        )

        # Navigate

        self.navigate_room_action_client = ActionClient(
            node,
            Navigate,
            "nav/navigate_room_x"
        )

        self.navigate_object_action_client = ActionClient(
            node,
            Navigate,
            "nav/navigate_object_x"
        )

        # Drive 

        self.drive_route_action_client = ActionClient(
            node,
            DriveRoute,
            "nav/drive_route"
        )

        # Nav2 (pkg_nav2): plans and drives to a pose in the map frame (tasks/nav2_go.py)

        self.nav2_action_client = ActionClient(
            node,
            NavigateToPose,
            "navigate_to_pose"
        )

        # Position in the map frame (SLAM) -> state.map_pose = (x, y, yaw_deg), None if unknown

        self.state.map_pose = None
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, node)
        node.create_timer(0.2, self.update_map_pose)

        # Vision
        self.StartModel = node.create_client(
            StartModel,
            "/start_model" 
        )

        self.StopModel = node.create_client(
            StopModel,
            "/stop_model" 
        )
        
        # Odometrie
        self.odom_sub = node.create_subscription(
            Odometry,
            'odom',
            self.odom_callback,
            10
        )
        
        # Gestures
        self.greet_action_client = ActionClient(
            node,
            PibGesturesInterface,
            "pib_gestures_interface"
        )

        # FaceFollow
        self.face_follow_client = ActionClient(
            node,
            PibFaceFollowInterface,
            "face_follow_interface"  # name of pib_facefollow_server (G1)
        )



    def update_map_pose(self):
        try:
            t = self.tf_buffer.lookup_transform("map", "base_footprint", Time())
        except TransformException:
            self.state.map_pose = None    # no SLAM / TF yet
            return
        q = t.transform.rotation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        self.state.map_pose = (t.transform.translation.x, t.transform.translation.y,
                               math.degrees(yaw))

    def odom_callback(self, msg: Odometry):
        self.state.current_position = (
            msg.pose.pose.position.x,
            msg.pose.pose.position.y,
        )

        self.state.current_orientation = msg.pose.pose.orientation
