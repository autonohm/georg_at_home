"""Drive to a pose with Nav2 (pkg_nav2, action navigate_to_pose).

The goal is a pose in the ``map`` frame of slam_toolbox, i.e. relative to where Georg was
switched on. Nav2 plans, drives and replans by itself; this module only sends the goal and
waits until Nav2 reports the result.

Taken from pkg_task_manager_burr (tasks/nav2_go.py, tested in the simulation).
"""

import asyncio
import math
import time

from action_msgs.msg import GoalStatus

from .timeout_watcher import as_asyncio_future

GOAL_RESPONSE_TIMEOUT_S = 10.0
GOAL_SEND_ATTEMPTS = 3
CANCEL_TIMEOUT_S = 2.0
FEEDBACK_LOG_PERIOD_S = 2.0


def make_goal(x: float, y: float, yaw: float):
    """NavigateToPose goal at (x, y) in the map frame, heading ``yaw`` (rad)."""
    from nav2_msgs.action import NavigateToPose
    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = 'map'
    goal.pose.pose.position.x, goal.pose.pose.position.y = float(x), float(y)
    goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
    goal.pose.pose.orientation.w = math.cos(yaw / 2.0)
    return goal


async def _cancel(handle, log):
    try:
        await asyncio.wait_for(as_asyncio_future(handle.cancel_goal_async()), CANCEL_TIMEOUT_S)
        log('[TASK] nav2: goal cancelled')
    except asyncio.TimeoutError:
        # normal after Ctrl+C (ROS no longer spins): the cancel request was sent anyway
        log('[TASK] nav2: cancel sent, no confirmation from Nav2')
    except Exception as exc:
        log(f'[TASK] nav2: COULD NOT CANCEL THE GOAL ({exc!r}) - stop Georg with the joystick!')


async def nav2_go(client, goal, timeout: float, abort_check=None, log=print) -> bool:
    """Send ``goal`` to Nav2 and wait. True only if Nav2 reports SUCCEEDED."""
    if not client.wait_for_server(timeout_sec=2.0):
        log('[TASK] nav2: navigate_to_pose not available (is pkg_nav2 running?)')
        return False

    last_feedback_log = [0.0]

    def on_feedback(msg):
        # runs in the ROS spin thread; only logs, every few seconds
        now = time.time()
        if now - last_feedback_log[0] >= FEEDBACK_LOG_PERIOD_S:
            last_feedback_log[0] = now
            log(f'[TASK] nav2: {msg.feedback.distance_remaining:.2f} m remaining')

    handle = None
    for attempt in range(1, GOAL_SEND_ATTEMPTS + 1):
        # the goal response can get lost (DDS); a new goal replaces the old one in Nav2
        try:
            handle = await asyncio.wait_for(
                as_asyncio_future(client.send_goal_async(goal, feedback_callback=on_feedback)),
                GOAL_RESPONSE_TIMEOUT_S)
            break
        except asyncio.TimeoutError:
            log(f'[TASK] nav2: no goal response (attempt {attempt}), sending again')
    if handle is None or not handle.accepted:
        log('[TASK] nav2: goal not accepted')
        return False

    result = as_asyncio_future(handle.get_result_async())
    start = time.time()
    try:
        while not result.done():
            if abort_check is not None and abort_check():
                log('[TASK] nav2: mission aborted')
                return False
            if time.time() - start > timeout:
                log(f'[TASK] nav2: timeout after {timeout:.0f} s')
                return False
            await asyncio.sleep(0.1)
    finally:
        # whatever ends the wait early (abort, timeout, error): Nav2 must not keep driving
        if not result.done():
            await _cancel(handle, log)

    response = result.result()
    if response.status == GoalStatus.STATUS_SUCCEEDED:
        return True
    r = response.result
    log(f'[TASK] nav2: status {response.status}, error {getattr(r, "error_code", "?")} '
        f'{getattr(r, "error_msg", "")}')
    return False
