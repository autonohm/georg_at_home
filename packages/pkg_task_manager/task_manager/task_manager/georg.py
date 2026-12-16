"""Georg's capabilities the agent calls directly: speech, listening, gestures, driving, pose.

Motion safety sits at the motors: pkg_safety locks Nav2 and the arms unless the operator holds
enable, cancels Nav2 goals at once and says why on safety/motion_decisions.

- RobotState: abort flag, map pose and the last safety refusal
- Georg: the clients and one awaitable call per capability
"""

from dataclasses import dataclass

from builtin_interfaces.msg import Duration
from georg_gesture_msgs.action import PibGesturesInterface
from georg_safety_msgs.msg import MotionDecision
from georg_speech_msgs.action import Listen, Speak
from nav2_msgs.action import NavigateToPose, Spin
from rclpy.action import ActionClient
from rclpy.node import Node

from .georg_pose import PoseTracker, pose_stamped
from .ros_calls import wait_for_action_result, wait_on_clock

SPEAK_TIMEOUT_S = 60.0  # long sentences take a while on the robot
UTTERANCE_MARGIN_S = 50.0  # speaking plus speech-to-text after the wait (bridge: 40 s)
GESTURE_TIMEOUT_S = 15.0
DRIVE_TIMEOUT_S = 300.0
SPIN_ALLOWANCE_S = 30  # Nav2 stops a turn after this
SPIN_TIMEOUT_S = 40.0


@dataclass
class RobotState:
    """State of the current mission or agent run."""

    abort_requested: bool = False  # set by cancel_mission and on shutdown
    map_pose: tuple[float, float, float] | None = None  # x, y [m], yaw [deg]; None = no SLAM
    refusal: tuple[float, str] = (0.0, "")  # last refusal of pkg_safety: node clock [s], reason


class Georg:
    """Clients of the capabilities; every call returns None or False on failure or abort."""

    def __init__(self, node: Node) -> None:
        """Creates the clients and the pose tracker on the task manager node.

        Args:
            node: Task manager node that owns them.
        """
        self.node = node
        self.state = RobotState()
        self.speak_client = ActionClient(node, Speak, "speech/speak")
        self.listen_client = ActionClient(node, Listen, "audio/listen")
        self.gesture_client = ActionClient(node, PibGesturesInterface, "pib_gestures_interface")
        self.drive_client = ActionClient(node, NavigateToPose, "navigate_to_pose")
        self.spin_client = ActionClient(node, Spin, "spin")
        self.pose_tracker = PoseTracker(node, self.state)
        node.create_subscription(MotionDecision, "safety/motion_decisions", self.on_decision, 10)

    def on_decision(self, msg: MotionDecision) -> None:
        """Keeps the last refusal, so a stopped drive can tell why.

        Args:
            msg: One decision of pkg_safety.
        """
        if not msg.approved:
            self.state.refusal = (self.now_s(), msg.reason)

    async def speak(self, text: str, language: str = "") -> bool:
        """Says a sentence.

        Args:
            text: The sentence.
            language: Language code, e.g. "de"; empty = the bridge's default.

        Returns:
            True when the bridge reports it spoken.
        """
        goal = Speak.Goal(text=text, language=language)
        result = await wait_for_action_result(
            self.speak_client, goal, SPEAK_TIMEOUT_S, self._aborted
        )
        return result is not None and result.success

    async def listen(self, wait_s: float) -> str | None:
        """Waits for one utterance.

        Args:
            wait_s: How long someone may take to start speaking [s].

        Returns:
            What was heard; "" if nobody spoke, None if listening failed.
        """
        goal = Listen.Goal(mode=Listen.Goal.MODE_SPEECH, timeout_sec=float(wait_s))
        result = await wait_for_action_result(
            self.listen_client, goal, wait_s + UTTERANCE_MARGIN_S, self._aborted
        )
        return None if result is None else result.transcript.strip()

    async def gesture(self, gesture: str, side: str = "", mode: str = "") -> bool:
        """Plays a pib gesture, e.g. ("greet_person", "right", "wave").

        Args:
            gesture: pib gesture name.
            side: Arm side, "left" or "right"; empty if the gesture has none.
            mode: Variant of the gesture.

        Returns:
            True on success (result code 0).
        """
        goal = PibGesturesInterface.Goal(pib_gesture=gesture, pib_side=side, pib_mode=mode)
        result = await wait_for_action_result(
            self.gesture_client, goal, GESTURE_TIMEOUT_S, self._aborted
        )
        return result is not None and result.success == 0

    async def wait(self, seconds: float) -> bool:
        """Waits on the node clock.

        Args:
            seconds: How long [s].

        Returns:
            False if aborted.
        """
        return await wait_on_clock(self.node.get_clock(), seconds, self._aborted)

    async def drive(self, pose: tuple[float, float, float]) -> bool:
        """Drives with Nav2.

        Args:
            pose: Goal (x [m], y [m], yaw [deg]) in the map frame.

        Returns:
            True if it arrived.
        """
        goal = NavigateToPose.Goal(pose=pose_stamped(*pose))
        goal.pose.header.stamp = self.node.get_clock().now().to_msg()
        result = await wait_for_action_result(
            self.drive_client, goal, DRIVE_TIMEOUT_S, self._aborted
        )
        return result is not None and result.error_code == 0

    async def spin(self, angle_rad: float) -> bool:
        """Turns on the spot.

        Args:
            angle_rad: Turn [rad], counterclockwise positive.

        Returns:
            True if the turn was completed.
        """
        goal = Spin.Goal(target_yaw=angle_rad, time_allowance=Duration(sec=SPIN_ALLOWANCE_S))
        result = await wait_for_action_result(self.spin_client, goal, SPIN_TIMEOUT_S, self._aborted)
        return result is not None and result.error_code == Spin.Result.NONE

    def refusal_since(self, start_s: float) -> str:
        """Tells why pkg_safety stopped motion.

        Args:
            start_s: Node clock [s] since when refusals count.

        Returns:
            The reason of the last refusal after start_s; empty if there was none.
        """
        stamp_s, reason = self.state.refusal
        return reason if stamp_s >= start_s else ""

    def now_s(self) -> float:
        """Reads the node clock.

        Returns:
            Node clock [s] (sim time in the simulation).
        """
        return self.node.get_clock().now().nanoseconds * 1e-9

    def _aborted(self) -> bool:
        return self.state.abort_requested
