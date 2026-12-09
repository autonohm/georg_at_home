"""The mission loop: runs tasks in order and applies the priority rules. No ROS in here.

- Outcome: how a mission ended
- Progress: what the loop reports before each task and at the end
- TaskManager: runs a task list, retries or discards failed tasks, stops on abort
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.branch import If
from georg_task_manager.tasks.priority import MAX_RETRIES, TaskPriority


class Outcome(Enum):
    """How a mission ended; None while it runs."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ABORTED = "aborted"


@dataclass(frozen=True)
class Progress:
    """State of the running mission."""

    task: str  # name of the current task; "Idle" at the end
    step: int  # tasks started so far, retries included
    total: int  # step plus the tasks still queued
    outcome: Outcome | None = None  # set only in the final report
    message: str = ""


class TaskManager:
    """Runs a mission: one task after the other, with retries by priority.

    LOW tasks are dropped on failure, MID tasks retried after the next task, HIGH and CRITICAL
    retried at once; a CRITICAL task out of retries fails the mission (MAX_RETRIES).
    """

    def __init__(
        self,
        robot: Any,
        state: Any,
        report: Callable[[Progress], None],
        log: Callable[[str], None],
    ) -> None:
        """Keeps what the tasks need and where the progress goes.

        Args:
            robot: Georg's ROS interfaces, passed to every task.
            state: Shared mission state; abort_requested is set here.
            report: Called before each task and once at the end.
            log: Writes one line to the log.
        """
        self.robot = robot
        self.state = state
        self.report = report
        self.log = log

    def request_abort(self) -> None:
        """Asks the running mission to stop; tasks that wait check abort_requested."""
        self.state.abort_requested = True

    async def run(self, tasks: list[BaseTask]) -> Outcome:
        """Runs the tasks until the list is done, the mission fails or it is aborted.

        Args:
            tasks: The mission's task list.

        Returns:
            How the mission ended.
        """
        self.state.abort_requested = False
        queue = deque(tasks)
        step = 0
        while queue:
            if self.state.abort_requested:
                return self._finish(Outcome.ABORTED, step, "aborted before the next task")
            task = queue.popleft()
            step += 1
            self.report(Progress(task.name, step, step + len(queue)))
            ok = await task.run(self.robot, self.state)
            self.log(f"{task.name}: {'ok' if ok else 'failed'}")
            if self.state.abort_requested:
                return self._finish(Outcome.ABORTED, step, f"aborted during {task.name}")
            if isinstance(task, If):
                queue.extendleft(reversed(task.branch))
            if not ok and not self._handle_failure(task, queue):
                return self._finish(Outcome.FAILED, step, f"{task.name} failed, out of retries")
        return self._finish(Outcome.SUCCEEDED, step, "all tasks done")

    def _handle_failure(self, task: BaseTask, queue: deque) -> bool:
        task.attempts += 1
        if task.attempts > MAX_RETRIES.get(task.priority, 0):
            if task.priority == TaskPriority.CRITICAL:
                return False
            self.log(f"{task.name} discarded ({task.priority.name})")
            return True
        if task.priority in (TaskPriority.HIGH, TaskPriority.CRITICAL):
            queue.appendleft(task)
        elif task.priority == TaskPriority.MID:
            queue.insert(min(1, len(queue)), task)
        return True

    def _finish(self, outcome: Outcome, step: int, message: str) -> Outcome:
        self.log(f"mission {outcome.value}: {message}")
        self.report(Progress("Idle", step, step, outcome, message))
        return outcome
