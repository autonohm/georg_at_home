"""Task that turns Georg once on the spot (Nav2 behavior spin) after L4 approved it.

While Georg turns, the perception sees all around him and pkg_perception remembers it.

- LookAround: asks safety/confirm_motion, then spins; state.turn_started_s marks the start
"""

import math
from typing import Any

from builtin_interfaces.msg import Duration
from nav2_msgs.action import Spin

from .base import BaseTask
from .navigate_place import confirm_motion
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result

TURN_RAD = 2.0 * math.pi
TIME_ALLOWANCE_S = 30  # Nav2 stops the turn after this
TIMEOUT_S = 40.0  # the task cancels the goal after this
NS_PER_S = 1e9


class LookAround(BaseTask):
    """Turns once on the spot; True if Nav2 completed the turn."""

    def __init__(self, requester: str, priority: TaskPriority = TaskPriority.LOW):
        """Stores who asks.

        Args:
            requester: Who asks L4, e.g. "agent".
            priority: What a failure means for the mission.
        """
        super().__init__("LookAround", priority)
        self.requester = requester

    async def run(self, robot: Any, state: Any) -> bool:
        """Asks L4, then spins 360 degrees.

        Args:
            robot: Georg with node, confirm_motion_client and spin_client.
            state: Mission state; needs map_pose, gets turn_started_s and refusal.

        Returns:
            True if L4 approved and the turn was completed.
        """
        state.turn_started_s = robot.node.get_clock().now().nanoseconds / NS_PER_S
        if state.map_pose is None:
            state.refusal = "no map pose yet"
            return False
        if not await confirm_motion(
            robot, state, self.requester, "turn on the spot", state.map_pose
        ):
            robot.node.get_logger().warn(f"LookAround: not turning, {state.refusal}")
            return False
        goal = Spin.Goal(target_yaw=TURN_RAD, time_allowance=Duration(sec=TIME_ALLOWANCE_S))
        result = await wait_for_action_result(
            robot.spin_client, goal, timeout=TIMEOUT_S, abort_check=lambda: state.abort_requested
        )
        return result is not None and result.error_code == Spin.Result.NONE
