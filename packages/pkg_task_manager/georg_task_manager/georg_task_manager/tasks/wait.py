"""Waiting on the node clock (sim time in the simulation), cancelled by an abort.

- Wait: task that waits a fixed time
- wait_until: waits for a condition with a timeout
"""

import asyncio
from typing import Any, Callable

from .base import BaseTask
from .priority import TaskPriority

POLL_S = 0.1
NS_PER_S = 1e9


class Wait(BaseTask):
    """Waits a fixed time, e.g. until a guest has put something into the hand."""

    def __init__(
        self, seconds: float, priority: TaskPriority = TaskPriority.LOW, poll_s: float = POLL_S
    ):
        """Stores the time.

        Args:
            seconds: How long to wait, on the node clock.
            priority: What a failure means for the mission.
            poll_s: Wall time between two checks.
        """
        super().__init__("Wait", priority)
        self.seconds = seconds
        self.poll_s = poll_s

    async def run(self, robot: Any, state: Any) -> bool:
        """Waits the time.

        Args:
            robot: Georg with node.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True after the time, False if the mission was aborted.
        """
        await wait_until(robot.node.get_clock(), lambda: False, self.seconds, state, self.poll_s)
        return not state.abort_requested


async def wait_until(
    clock: Any, condition: Callable[[], bool], timeout_s: float, state: Any, poll_s: float
) -> bool:
    """Waits until the condition holds, the time is up or the mission is aborted.

    Args:
        clock: Node clock; with use_sim_time it follows the simulation.
        condition: Checked every poll_s.
        timeout_s: Longest wait on the clock.
        state: Mission state with abort_requested.
        poll_s: Wall time between two checks.

    Returns:
        True if the condition held in time.
    """
    end_ns = clock.now().nanoseconds + timeout_s * NS_PER_S
    while not condition():
        if state.abort_requested or clock.now().nanoseconds >= end_ns:
            return False
        await asyncio.sleep(poll_s)
    return True
