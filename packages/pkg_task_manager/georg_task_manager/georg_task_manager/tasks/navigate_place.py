"""Task that drives to a named place after L4 (pkg_safety) approved the motion.

- Spot: place, position and what to face there
- NavigatePlace: asks safety/confirm_motion, then drives like NavigatePose
- confirm_motion: asks L4 for one motion (also used by LookAround)
- facing_pose: goal at the place, facing what is there or the direction of travel
- confirm_request: the ConfirmMotion request for a goal
"""

import math
from dataclasses import dataclass
from typing import Any

from geometry_msgs.msg import PoseStamped
from georg_safety_msgs.srv import ConfirmMotion

from .base import BaseTask
from .navigate_pose import TIMEOUT_S, NavigatePose, Pose
from .priority import TaskPriority
from .timeout_watcher import wait_for_service_result

CONFIRM_TIMEOUT_S = 5.0


@dataclass(frozen=True)
class Spot:
    """A place to drive to.

    Attributes:
        name: Name of the place, for L4 and logs.
        position: x, y of the place in the map frame [m].
        look_at: x, y Georg faces on arrival (e.g. the table of the place); None = the way.
    """

    name: str
    position: tuple[float, float]
    look_at: tuple[float, float] | None = None


class NavigatePlace(BaseTask):
    """Drives to a place; False if L4 refuses or Nav2 does not reach it."""

    def __init__(self, spot: Spot, requester: str, priority: TaskPriority = TaskPriority.LOW):
        """Stores the goal.

        Args:
            spot: Where to go and what to face there.
            requester: Who asks L4, e.g. "agent".
            priority: What a failure means for the mission.
        """
        super().__init__(f"NavigatePlace({spot.name})", priority)
        self.spot = spot
        self.requester = requester

    async def run(self, robot: Any, state: Any) -> bool:
        """Asks L4, then drives; state.refusal holds L4's reason when refused.

        Args:
            robot: Georg with confirm_motion_client and nav2_action_client.
            state: Mission state; map_pose gives the direction, abort_requested cancels.

        Returns:
            True if L4 approved and Nav2 reached the place.
        """
        pose = facing_pose(state.map_pose, self.spot)
        description = f"drive to {self.spot.name}"
        if not await confirm_motion(robot, state, self.requester, description, pose):
            robot.node.get_logger().warn(f"{self.name}: not driving, {state.refusal}")
            return False
        return await NavigatePose(pose, TIMEOUT_S).run(robot, state)


async def confirm_motion(
    robot: Any, state: Any, requester: str, description: str, pose: Pose
) -> bool:
    """Asks L4 (pkg_safety) whether a motion may start; state.refusal holds the reason if not.

    Args:
        robot: Georg with confirm_motion_client.
        state: Mission state; abort_requested stops waiting.
        requester: Who asks, e.g. "agent".
        description: What will move, e.g. "drive to Esstisch".
        pose: Goal (x, y, yaw_deg) in the map frame.

    Returns:
        True if L4 approved.
    """
    response = await wait_for_service_result(
        robot.confirm_motion_client,
        confirm_request(requester, description, pose),
        timeout=CONFIRM_TIMEOUT_S,
        abort_check=lambda: state.abort_requested,
    )
    state.refusal = "safety/confirm_motion did not answer" if response is None else ""
    if response is not None and not response.approved:
        state.refusal = response.reason
    return not state.refusal


def facing_pose(start: Pose | None, spot: Spot) -> Pose:
    """Goal at the place, facing spot.look_at, else the way from the start to it.

    Args:
        start: Current (x, y, yaw_deg) in the map frame; None keeps yaw 0 without look_at.
        spot: The place.

    Returns:
        (x, y, yaw_deg) of the goal.
    """
    x, y = spot.position
    if spot.look_at is not None:
        return x, y, math.degrees(math.atan2(spot.look_at[1] - y, spot.look_at[0] - x))
    if start is None:
        return x, y, 0.0
    return x, y, math.degrees(math.atan2(y - start[1], x - start[0]))


def confirm_request(requester: str, description: str, pose: Pose) -> ConfirmMotion.Request:
    """Builds the L4 request for a goal in the map frame.

    Args:
        requester: Who asks, e.g. "agent".
        description: What will move, e.g. "drive to Esstisch".
        pose: Goal (x, y, yaw_deg) in the map frame.

    Returns:
        The request with the goal as PoseStamped.
    """
    goal = PoseStamped()
    goal.header.frame_id = "map"
    goal.pose.position.x, goal.pose.position.y = pose[0], pose[1]
    half_yaw = math.radians(pose[2]) / 2.0
    goal.pose.orientation.z, goal.pose.orientation.w = math.sin(half_yaw), math.cos(half_yaw)
    return ConfirmMotion.Request(requester=requester, description=description, goal=goal)
