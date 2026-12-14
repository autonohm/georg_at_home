"""Task that chooses between two task lists while the mission runs.

- If: evaluates its condition when reached; the task manager inserts the chosen branch
"""

import inspect
from typing import Any, Callable

from .base import BaseTask


class If(BaseTask):
    """Conditional branch inside a mission list.

    cond(state) is evaluated when the task is reached (not when the mission is built), so it
    can use results of earlier tasks. Branches may contain further If tasks.

    Example:
        If(lambda s: heard_yes(answer), then=[greet_person("right")], otherwise=[])
    """

    def __init__(
        self, cond: Callable[[Any], Any], then: list, otherwise: list = (), name: str = "If"
    ):
        """Stores condition and branches.

        Args:
            cond: Function of the mission state; may return an awaitable.
            then: Tasks run if cond is true.
            otherwise: Tasks run if cond is false.
            name: Name in logs and in mission_status.

        Raises:
            TypeError: cond is a value instead of a function (it would be evaluated too early).
        """
        if not callable(cond):
            raise TypeError(
                f"If: cond must be a function, e.g. lambda state: ... (got {type(cond).__name__})"
            )
        super().__init__(name)
        self.cond = cond
        self.then = list(then)
        self.otherwise = list(otherwise)
        self.branch: list = []

    async def run(self, robot: Any, state: Any) -> bool:
        """Evaluates the condition and keeps the chosen branch in self.branch.

        Args:
            robot: Unused.
            state: Mission state passed to the condition.

        Returns:
            Always True.
        """
        del robot
        value = self.cond(state)
        if inspect.isawaitable(value):
            value = await value
        self.branch = self.then if value else self.otherwise
        return True
