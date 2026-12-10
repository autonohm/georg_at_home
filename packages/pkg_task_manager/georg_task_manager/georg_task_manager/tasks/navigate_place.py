"""Task that drives to a named place after L4 (pkg_safety) approved the motion.

- Spot: place, position and what to face there
- NavigatePlace: asks safety/confirm_motion, then drives like NavigatePose
- confirm_motion: asks L4 for one motion (also used by LookAround)
- facing_pose: goal at the place, facing the direction of travel
- turn_to_look_at, spin_by: after arrival turn to what is at the place (spin_by also LookAround)
- confirm_request: the ConfirmMotion request for a goal
"""

import math
from dataclasses import dataclass
from typing import Any

from builtin_interfaces.msg import Duration
from geometry_msgs.msg import PoseStamped
from georg_safety_msgs.srv import ConfirmMotion
from nav2_msgs.action import Spin

from .base import BaseTask
from .navigate_pose import TIMEOUT_S, NavigatePose, Pose
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result, wait_for_service_result

CONFIRM_TIMEOUT_S = 5.0
SPIN_ALLOWANCE_S = 30  # Nav2 stops a turn after this
SPIN_TIMEOUT_S = 40.0  # the task cancels the turn after this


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
        """Asks L4, drives facing the way, then tries to face what is at the place.

        With the furniture heading in the Nav2 goal the controller reached the table spot but
        could not turn there and gave up (results/2026-12-10/p7_regression_agent_3); a narrow
        spot may have no room to turn (REVIEW N20), so the last turn is tried, not required.

        Args:
            robot: Georg with confirm_motion_client, nav2_action_client and spin_client.
            state: Mission state; map_pose gives the direction, abort_requested cancels.

        Returns:
            True if L4 approved and Nav2 reached the place.
        """
        pose = facing_pose(state.map_pose, self.spot)
        description = f"drive to {self.spot.name}"
        if not await confirm_motion(robot, state, self.requester, description, pose):
            robot.node.get_logger().warn(f"{self.name}: not driving, {state.refusal}")
            return False
        if not await NavigatePose(pose, TIMEOUT_S).run(robot, state):
            return False
        angle_rad = turn_to_look_at(pose, self.spot)
        if angle_rad and not await spin_by(robot, state, angle_rad):
            robot.node.get_logger().warn(f"{self.name}: no room to face what is there")
        return True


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
    """Goal at the place, facing the way from the start to it.

    Args:
        start: Current (x, y, yaw_deg) in the map frame; None keeps yaw 0.
        spot: The place.

    Returns:
        (x, y, yaw_deg) of the goal.
    """
    x, y = spot.position
    if start is None:
        return x, y, 0.0
    return x, y, math.degrees(math.atan2(y - start[1], x - start[0]))


def turn_to_look_at(arrival: Pose, spot: Spot) -> float:
    """Angle to turn after arrival so Georg faces spot.look_at.

    Args:
        arrival: Goal (x, y, yaw_deg) Georg arrived at.
        spot: The place.

    Returns:
        Turn in radians, counterclockwise positive, within [-pi, pi]; 0 without look_at.
    """
    if spot.look_at is None:
        return 0.0
    x, y, yaw_deg = arrival
    angle = math.atan2(spot.look_at[1] - y, spot.look_at[0] - x) - math.radians(yaw_deg)
    return math.atan2(math.sin(angle), math.cos(angle))


async def spin_by(robot: Any, state: Any, angle_rad: float) -> bool:
    """Turns on the spot with Nav2's spin behavior.

    Args:
        robot: Georg with spin_client.
        state: Mission state; abort_requested cancels the turn.
        angle_rad: Turn, counterclockwise positive [rad].

    Returns:
        True if the turn was completed (False e.g. when there is no room to turn).
    """
    goal = Spin.Goal(target_yaw=angle_rad, time_allowance=Duration(sec=SPIN_ALLOWANCE_S))
    result = await wait_for_action_result(
        robot.spin_client, goal, timeout=SPIN_TIMEOUT_S, abort_check=lambda: state.abort_requested
    )
    return result is not None and result.error_code == Spin.Result.NONE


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
