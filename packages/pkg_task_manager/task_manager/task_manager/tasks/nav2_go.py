"""Drive to a pose with Nav2 (pkg_nav2, action navigate_to_pose).

The goal is a pose in the ``map`` frame of slam_toolbox, i.e. relative to where Georg was
switched on. Nav2 plans, drives and replans by itself; this module only sends the goal and
waits until Nav2 reports the result. Taken from pkg_task_manager_burr (tested in the sim).

- make_goal: NavigateToPose goal from x, y, yaw
- nav2_go: send the goal, wait, cancel on abort, timeout or error
"""

import asyncio
import math
import time
from typing import Any, Callable

from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose

from .timeout_watcher import AbortCheck, as_asyncio_future, cancel_goal, send_goal

FEEDBACK_LOG_PERIOD_S = 2.0


def make_goal(x: float, y: float, yaw: float) -> NavigateToPose.Goal:
    """Build a NavigateToPose goal in the map frame.

    Args:
        x: Goal x in metres.
        y: Goal y in metres.
        yaw: Goal heading in radians.

    Returns:
        The goal message.
    """
    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = "map"
    goal.pose.pose.position.x, goal.pose.pose.position.y = float(x), float(y)
    goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
    goal.pose.pose.orientation.w = math.cos(yaw / 2.0)
    return goal


async def nav2_go(
    client: Any,
    goal: NavigateToPose.Goal,
    timeout: float,
    abort_check: AbortCheck = None,
    log: Callable[[str], None] = print,
) -> bool:
    """Send ``goal`` to Nav2 and wait; Nav2 must not keep driving when this ends early.

    Args:
        client: ActionClient for navigate_to_pose.
        goal: Goal from make_goal.
        timeout: Maximum driving time in seconds.
        abort_check: Returns True when the mission is aborted, or None.
        log: Receives progress and error lines.

    Returns:
        True only if Nav2 reports SUCCEEDED.
    """
    if not client.wait_for_server(timeout_sec=2.0):
        log("[TASK] nav2: navigate_to_pose not available (is pkg_nav2 running?)")
        return False
    handle = await send_goal(client, goal, feedback_callback=_feedback_logger(log))
    if handle is None or not handle.accepted:
        log("[TASK] nav2: goal not accepted")
        return False

    result = as_asyncio_future(handle.get_result_async())
    try:
        reason = await _wait_until_done(result, timeout, abort_check)
    finally:
        # whatever ends the wait early (abort, timeout, error): Nav2 must not keep driving
        if not result.done():
            await cancel_goal(handle)
    if reason:
        log(f"[TASK] nav2: {reason}")
        return False

    response = result.result()
    if response.status == GoalStatus.STATUS_SUCCEEDED:
        return True
    log(
        f"[TASK] nav2: status {response.status}, error {response.result.error_code} {response.result.error_msg}"
    )
    return False


async def _wait_until_done(result: asyncio.Future, timeout: float, abort_check: AbortCheck) -> str:
    start = time.time()
    while not result.done():
        if abort_check is not None and abort_check():
            return "mission aborted"
        if time.time() - start > timeout:
            return f"timeout after {timeout:.0f} s"
        await asyncio.sleep(0.1)
    return ""


def _feedback_logger(log: Callable[[str], None]) -> Callable[[Any], None]:
    last = [0.0]

    def on_feedback(msg: Any) -> None:
        # runs in the ROS spin thread; only logs, every few seconds
        if time.time() - last[0] >= FEEDBACK_LOG_PERIOD_S:
            last[0] = time.time()
            log(f"[TASK] nav2: {msg.feedback.distance_remaining:.2f} m remaining")

    return on_feedback
