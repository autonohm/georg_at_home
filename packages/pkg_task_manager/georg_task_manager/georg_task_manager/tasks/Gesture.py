"""Task that plays a gesture of pib_gestures_server towards a point.

- Gesture: task that sends the gesture goal and waits for its result
- gesture_goal: builds the PibGesturesInterface goal
"""

from typing import Any

from geometry_msgs.msg import Vector3
from georg_gesture_msgs.action import PibGesturesInterface

from .base import BaseTask
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result

GESTURE_TIMEOUT_S = 15.0


class Gesture(BaseTask):
    """Plays a gesture such as look_at towards a point in the camera frame."""

    def __init__(
        self, mode: str, vx: float, vy: float, vz: float, priority: TaskPriority = TaskPriority.LOW
    ):  # pylint: disable=too-many-arguments,too-many-positional-arguments  # missions call it so
        """Stores the gesture and its target point.

        Args:
            mode: Gesture name of pib_gestures, e.g. "look_at".
            vx: Target x in the camera frame, in mm (pib_gestures unit).
            vy: Target y in the camera frame, in mm.
            vz: Target z in the camera frame, in mm.
            priority: What a failure means for the mission.
        """
        super().__init__("Gesture", priority)
        self.mode = mode
        self.vector = (vx, vy, vz)

    async def run(self, robot: Any, state: Any) -> bool:
        """Sends the gesture goal and waits for the result.

        Args:
            robot: Georg with node and greet_action_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if the gesture server reports success (0).
        """
        robot.node.get_logger().info(f"Gesture {self.mode}: started")
        state.is_greeting_guest = True
        result = await wait_for_action_result(
            robot.greet_action_client,
            gesture_goal(self.mode, self.vector),
            timeout=GESTURE_TIMEOUT_S,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        state.is_greeting_guest = False
        # pib_gestures_server reports success as 0
        ok = result is not None and result.success == 0
        robot.node.get_logger().info(f"Gesture {self.mode}: {'done' if ok else 'failed'}")
        return ok


def gesture_goal(mode: str, vector: tuple[float, float, float]) -> PibGesturesInterface.Goal:
    """Builds the goal for pib_gestures_server.

    Args:
        mode: Gesture name of pib_gestures, e.g. "look_at".
        vector: Target point (x, y, z) in the camera frame, in mm.

    Returns:
        Goal with side, mode and hand "none" (what look_at and locate_object expect).
    """
    goal = PibGesturesInterface.Goal()
    goal.pib_gesture = mode
    goal.has_input_vector = True
    goal.input_vector = Vector3(x=vector[0], y=vector[1], z=vector[2])
    goal.pib_side = "none"
    goal.pib_mode = "none"
    goal.pib_hand = "none"
    return goal
