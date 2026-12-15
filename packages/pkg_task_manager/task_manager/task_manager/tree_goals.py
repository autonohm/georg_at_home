"""Wait for actual ROS goal completion when a behavior-tree leaf stops.

- StepActions: tracks submitted ROS goals and drains them even after a late response.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Event
from typing import Any
from uuid import uuid4

from action_msgs.msg import GoalStatus
from btcpp_ros2_interfaces.action import ExecuteTree
from rclpy.action import ActionClient

from .core import Outcome
from .tasks.timeout_watcher import as_asyncio_future

POLL_S = 0.02


@dataclass
class TreeRun:
    """One tree executing in the mission worker.

    Attributes:
        mission_id: Catalog name of the XML mission.
        loop: The worker's asyncio loop.
        request_id: Parent RAI request ID, when the tree is a child run.
        run_id: Unique correlation ID for this attempt.
        closing: Stops admissions and tells active leaves to abort.
        active: Step IDs and resources currently held by leaves.
    """

    mission_id: str
    loop: asyncio.AbstractEventLoop
    request_id: str = ""
    run_id: str = field(default_factory=lambda: uuid4().hex)
    closing: Event = field(default_factory=Event)
    active: dict[str, str] = field(default_factory=dict)


@dataclass
class StepActions:
    """Track requests for one action client during one behavior-tree leaf.

    Attributes:
        client: ROS ActionClient used by an existing task.
        requests: ROS futures for every submitted goal.
    """

    client: Any
    requests: list = field(default_factory=list)

    def wait_for_server(self, timeout_sec: float) -> bool:
        """Wait for the action server from the mission worker.

        Args:
            timeout_sec: Maximum wait in seconds.

        Returns:
            Whether the action server is available.
        """
        return self.client.wait_for_server(timeout_sec=timeout_sec)

    def send_goal_async(self, goal: Any, feedback_callback: Any = None) -> Any:
        """Remember the goal request so a late goal can be canceled.

        Args:
            goal: ROS action goal to send.
            feedback_callback: Optional feedback callback.

        Returns:
            ROS future for the accepted or rejected goal.
        """
        if self.requests and not self.requests[-1].done():
            return self.requests[-1]
        request = self.client.send_goal_async(goal, feedback_callback=feedback_callback)
        self.requests.append(request)
        return request

    async def finish(self) -> None:
        """Cancel unfinished goals and wait for their terminal ROS result."""
        await asyncio.gather(*(settle_request(request) for request in self.requests))


async def settle_request(request: Any) -> None:
    """Wait for a submitted goal and cancel it if it is still active.

    Args:
        request: ROS future for the goal handle.
    """
    handle = await as_asyncio_future(request)
    if handle is None or not handle.accepted:
        return
    result = handle.get_result_async()
    if not result.done():
        handle.cancel_goal_async()
    await as_asyncio_future(result)


async def execute_tree(
    client: ActionClient,
    goal: ExecuteTree.Goal,
    canceled: Callable[[], bool],
    close: Callable[[], None],
) -> tuple[Outcome, str]:
    """Start the runner Action and wait for its result or a confirmed cancellation.

    Args:
        client: ROS ActionClient for the tree runner.
        goal: Tree ID and per-run correlation ID.
        canceled: Reads the parent mission's cancellation flag.
        close: Closes admissions for the tree's leaf steps.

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
        close()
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
