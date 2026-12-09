"""Task that plays a gesture of pib_gestures_server.

- GestureSpec: gesture name, optional target point, side, mode and hand
- Gesture: task that sends the gesture goal and waits for its result
- gesture_goal: builds the PibGesturesInterface goal
"""

from dataclasses import dataclass
from typing import Any

from geometry_msgs.msg import Vector3
from georg_gesture_msgs.action import PibGesturesInterface

from .base import BaseTask
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result

GESTURE_TIMEOUT_S = 15.0
NONE = "none"  # pib_gestures' value for "not used"


@dataclass(frozen=True)
class GestureSpec:
    """What pib_gestures should do; see tasks/gestures.py for the gestures the missions use."""

    gesture: str  # e.g. "look_at", "go_rest", "open_hand"
    target_mm: tuple[float, float, float] | None = None  # point in the camera frame, in mm
    side: str = NONE  # "left" / "right"
    mode: str = NONE  # e.g. "arms_down", "wave", "horizontal_hand"
    hand: str = NONE  # e.g. "open_hand"


class Gesture(BaseTask):
    """Plays one gesture; failures are normal in the sim (no pib-sdk-service)."""

    def __init__(self, spec: GestureSpec, priority: TaskPriority = TaskPriority.LOW):
        """Stores the gesture.

        Args:
            spec: Gesture, target and options.
            priority: What a failure means for the mission.
        """
        super().__init__(spec.gesture, priority)
        self.spec = spec

    async def run(self, robot: Any, state: Any) -> bool:
        """Sends the gesture goal and waits for the result.

        Args:
            robot: Georg with node and greet_action_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if the gesture server reports success (0).
        """
        result = await wait_for_action_result(
            robot.greet_action_client,
            gesture_goal(self.spec),
            timeout=GESTURE_TIMEOUT_S,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        # pib_gestures_server reports success as 0
        ok = result is not None and result.success == 0
        robot.node.get_logger().info(f"Gesture {self.spec.gesture}: {'done' if ok else 'failed'}")
        return ok


def gesture_goal(spec: GestureSpec) -> PibGesturesInterface.Goal:
    """Builds the goal for pib_gestures_server.

    Args:
        spec: Gesture, target and options.

    Returns:
        The goal; without target has_input_vector is False.
    """
    goal = PibGesturesInterface.Goal(pib_gesture=spec.gesture, pib_side=spec.side)
    goal.pib_mode, goal.pib_hand = spec.mode, spec.hand
    if spec.target_mm is not None:
        x, y, z = (float(value) for value in spec.target_mm)
        goal.has_input_vector = True
        goal.input_vector = Vector3(x=x, y=y, z=z)
    return goal
