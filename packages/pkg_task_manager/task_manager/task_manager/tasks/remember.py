"""Task that stores something in the mission while it runs, e.g. a heard name.

- Remember: calls a function with the mission state
"""

from typing import Any, Callable

from .base import BaseTask
from .priority import TaskPriority


class Remember(BaseTask):
    """Runs a function of the state between two tasks."""

    def __init__(self, func: Callable[[Any], None], priority: TaskPriority = TaskPriority.LOW):
        """Stores the function.

        Args:
            func: Called with the mission state when the task runs.
            priority: What a failure means for the mission.
        """
        super().__init__("Remember", priority)
        self.func = func

    async def run(self, robot: Any, state: Any) -> bool:
        """Calls the function.

        Args:
            robot: Unused.
            state: Mission state passed to the function.

        Returns:
            Always True; an error in the function is a bug and ends the mission loudly.
        """
        del robot
        self.func(state)
        return True
