"""Run one ExecuteTree goal of the mission runner to its confirmed end.

- execute_tree: start the runner action, wait for its result or a confirmed cancellation
"""

import asyncio
from collections.abc import Callable

from action_msgs.msg import GoalStatus
from btcpp_ros2_interfaces.action import ExecuteTree
from rclpy.action import ActionClient

from .core import Outcome
from .ros_calls import as_asyncio_future

POLL_S = 0.02


async def execute_tree(
    client: ActionClient,
    goal: ExecuteTree.Goal,
    canceled: Callable[[], bool],
) -> tuple[Outcome, str]:
    """Start the runner Action and wait for its result or a confirmed cancellation.

    Args:
        client: ROS ActionClient for the tree runner.
        goal: Mission ID and payload.
        canceled: Reads the run's cancellation flag.

    Returns:
        Final outcome and reason to publish.
    """
    if canceled():
        return Outcome.ABORTED, "mission canceled"
    if not client.server_is_ready():
        return Outcome.FAILED, "mission runner is unavailable"
    accepted = as_asyncio_future(client.send_goal_async(goal))
    if not await _wait_for_runner(client, accepted):
        return Outcome.FAILED, "mission runner disconnected"
    handle = accepted.result()
    if not handle.accepted:
        return Outcome.FAILED, "mission runner rejected the goal"
    result = as_asyncio_future(handle.get_result_async())
    online = await _wait_for_runner(client, result, canceled)
    if canceled():
        if online and not result.done():
            handle.cancel_goal_async()
            await _wait_for_runner(client, result)
        return Outcome.ABORTED, "mission canceled"
    if not online:
        return Outcome.FAILED, "mission runner disconnected"
    reply = result.result()
    if reply.status == GoalStatus.STATUS_SUCCEEDED:
        return Outcome.SUCCEEDED, "all steps done"
    return Outcome.FAILED, reply.result.return_message or "a behavior tree step failed"


async def _wait_for_runner(
    client: ActionClient, pending: asyncio.Future, interrupted: Callable[[], bool] | None = None
) -> bool:
    while not pending.done():
        if interrupted is not None and interrupted():
            return client.server_is_ready()
        if not client.server_is_ready():
            return False
        await asyncio.sleep(POLL_S)
    return True
