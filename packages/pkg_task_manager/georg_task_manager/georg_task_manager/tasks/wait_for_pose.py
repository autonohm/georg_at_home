"""Task that waits until Georg knows its position in the map frame.

- WaitForPose: replaces a fixed Wait before reading state.map_pose
"""

import asyncio
import time
from typing import Any

from .base import BaseTask
from .priority import TaskPriority

POLL_PERIOD_S = 0.1


class WaitForPose(BaseTask):
    """Wait until state.map_pose is set (TF map -> base_footprint known)."""

    def __init__(self, timeout_s: float = 10.0, priority: TaskPriority = TaskPriority.LOW):
        """Create the task.

        Args:
            timeout_s: Maximum wait in seconds.
            priority: Failure handling of the task manager.
        """
        super().__init__("WaitForPose", priority)
        self.timeout_s = timeout_s

    async def run(self, robot: Any, state: Any) -> bool:
        """Poll the pose until it is known, the mission is aborted or time runs out.

        Args:
            robot: Georg's interfaces (unused).
            state: Robot state with map_pose and abort_requested.

        Returns:
            True if the pose is known.
        """
        del robot
        start = time.time()
        while state.map_pose is None:
            if getattr(state, "abort_requested", False) or time.time() - start > self.timeout_s:
                print("[TASK] WaitForPose: no position in the map (is SLAM running?)")
                return False
            await asyncio.sleep(POLL_PERIOD_S)
        return True
