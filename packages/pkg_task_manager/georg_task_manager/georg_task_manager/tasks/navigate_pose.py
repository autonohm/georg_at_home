"""Task that drives to a pose in the map frame with Nav2 (action navigate_to_pose).

    NavigatePose((1.0, 0.0, 0.0))     # 1 m along x of the start pose
    NavigatePose(lambda s: (s.map_pose[0], s.map_pose[1], s.map_pose[2] + 90.0))  # turn

The map frame is the SLAM map: its origin is where Georg was started.

- NavigatePose: task that sends the goal and waits until Nav2 reached it
- resolve_pose: the pose of the task, fixed or computed from the mission state
"""

import math
from typing import Any, Callable

from . import nav2_go
from .base import BaseTask
from .priority import TaskPriority

TIMEOUT_S = 180.0

Pose = tuple[float, float, float]  # x, y in metres, yaw in degrees, map frame


class NavigatePose(BaseTask):
    """Drives to a pose; True only when Nav2 reports the goal reached."""

    def __init__(
        self,
        pose: Pose | Callable[[Any], Pose],
        timeout_s: float = TIMEOUT_S,
        priority: TaskPriority = TaskPriority.LOW,
    ):
        """Stores the goal.

        Args:
            pose: (x, y, yaw_deg) in the map frame, or a function of the mission state.
            timeout_s: Longest drive before the goal is cancelled.
            priority: What a failure means for the mission.
        """
        super().__init__("NavigatePose", priority)
        self.pose = pose
        self.timeout_s = timeout_s

    async def run(self, robot: Any, state: Any) -> bool:
        """Sends the goal to Nav2 and waits for the result.

        Args:
            robot: Georg with node and nav2_action_client.
            state: Mission state; abort_requested cancels the goal.

        Returns:
            True if the goal was reached.
        """
        x, y, yaw_deg = resolve_pose(self.pose, state)
        target = f"({x:.2f}, {y:.2f}, {yaw_deg:.0f} deg)"
        robot.node.get_logger().info(f"NavigatePose: driving to {target}")
        ok = await nav2_go.nav2_go(
            robot.nav2_action_client,
            nav2_go.make_goal(x, y, math.radians(yaw_deg)),
            timeout=self.timeout_s,
            abort_check=lambda: state.abort_requested,
        )
        robot.node.get_logger().info(f"NavigatePose: {'reached' if ok else 'failed'} {target}")
        return ok


def resolve_pose(pose: Pose | Callable[[Any], Pose], state: Any) -> Pose:
    """Returns the goal pose, computed from the state if it is a function.

    Args:
        pose: (x, y, yaw_deg) or a function of the mission state.
        state: Mission state passed to the function.

    Returns:
        (x, y, yaw_deg) as floats.
    """
    x, y, yaw_deg = pose(state) if callable(pose) else pose
    return float(x), float(y), float(yaw_deg)
