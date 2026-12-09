"""Task that waits until Georg knows its position in the map frame.

- WaitForPose: replaces a fixed Wait before reading state.map_pose
"""

from typing import Any

from .base import BaseTask
from .priority import TaskPriority
from .wait import POLL_S, wait_until


class WaitForPose(BaseTask):
    """Wait until state.map_pose is set (TF map -> base_footprint known)."""

    def __init__(
        self,
        timeout_s: float = 10.0,
        priority: TaskPriority = TaskPriority.LOW,
        poll_s: float = POLL_S,
    ):
        """Create the task.

        Args:
            timeout_s: Maximum wait on the node clock.
            priority: Failure handling of the task manager.
            poll_s: Wall time between two checks.
        """
        super().__init__("WaitForPose", priority)
        self.timeout_s = timeout_s
        self.poll_s = poll_s

    async def run(self, robot: Any, state: Any) -> bool:
        """Poll the pose until it is known, the mission is aborted or time runs out.

        Args:
            robot: Georg with node.
            state: Robot state with map_pose and abort_requested.

        Returns:
            True if the pose is known.
        """
        clock = robot.node.get_clock()
        known = await wait_until(
            clock, lambda: state.map_pose is not None, self.timeout_s, state, self.poll_s
        )
        if not known:
            robot.node.get_logger().warning("WaitForPose: no position in the map (SLAM running?)")
        return known
