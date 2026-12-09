"""Base class of all mission tasks.

- BaseTask: name, priority and attempt counter; subclasses implement run
"""

from typing import Any

from .priority import TaskPriority


class BaseTask:
    """One step of a mission, run by the task manager."""

    def __init__(self, name: str, priority: TaskPriority = TaskPriority.LOW):
        """Create the task.

        Args:
            name: Name shown in logs and on the current-task topic.
            priority: Failure handling of the task manager.
        """
        self.name = name
        self.priority = priority
        self.attempts = 0

    async def run(self, robot: Any, state: Any) -> bool:
        """Run the task once.

        Args:
            robot: Georg's ROS interfaces.
            state: Shared robot state of the mission.

        Returns:
            True on success.

        Raises:
            NotImplementedError: Subclasses must implement run.
        """
        raise NotImplementedError
