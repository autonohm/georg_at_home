"""Tests for the mission loop: priority rules, If branches, abort and progress (no ROS)."""

import asyncio
from types import SimpleNamespace

from georg_task_manager.task_manager import Outcome, TaskManager
from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.branch import If
from georg_task_manager.tasks.priority import TaskPriority


class Step(BaseTask):
    """Task that records its run and fails the first `failures` times."""

    def __init__(self, name, log, failures=0, priority=TaskPriority.LOW, on_run=None):
        super().__init__(name, priority)
        self.log = log
        self.failures = failures
        self.on_run = on_run

    async def run(self, robot, state):
        self.log.append(self.name)
        if self.on_run:
            self.on_run(state)
        if self.failures > 0:
            self.failures -= 1
            return False
        return True


def run_mission(tasks, manager=None):
    state = SimpleNamespace()
    progress = []
    manager = manager or TaskManager(None, state, progress.append, lambda _msg: None)
    outcome = asyncio.run(manager.run(tasks))
    return outcome, progress


def test_all_tasks_succeed_in_order_and_progress_counts_steps():
    log = []
    outcome, progress = run_mission([Step("a", log), Step("b", log)])
    assert outcome is Outcome.SUCCEEDED
    assert log == ["a", "b"]
    assert [(p.task, p.step, p.total) for p in progress[:-1]] == [("a", 1, 2), ("b", 2, 2)]
    assert progress[-1].outcome is Outcome.SUCCEEDED


def test_low_failure_is_discarded_and_mission_goes_on():
    log = []
    outcome, _ = run_mission([Step("low", log, failures=1), Step("next", log)])
    assert outcome is Outcome.SUCCEEDED
    assert log == ["low", "next"]


def test_mid_failure_is_retried_after_the_next_task():
    log = []
    tasks = [Step("mid", log, failures=1, priority=TaskPriority.MID), Step("next", log)]
    assert run_mission(tasks)[0] is Outcome.SUCCEEDED
    assert log == ["mid", "next", "mid"]


def test_high_failure_is_retried_at_once_up_to_three_times():
    log = []
    tasks = [Step("high", log, failures=3, priority=TaskPriority.HIGH), Step("next", log)]
    assert run_mission(tasks)[0] is Outcome.SUCCEEDED
    assert log == ["high"] * 4 + ["next"]


def test_critical_failure_out_of_retries_fails_the_mission():
    log = []
    tasks = [Step("critical", log, failures=9, priority=TaskPriority.CRITICAL), Step("next", log)]
    outcome, progress = run_mission(tasks)
    assert outcome is Outcome.FAILED
    assert log == ["critical"] * 4
    assert "critical" in progress[-1].message


def test_if_inserts_the_chosen_branch_before_the_rest():
    log = []
    tasks = [If(lambda s: True, then=[Step("then", log)], otherwise=[Step("else", log)]),
             Step("after", log)]  # fmt: skip
    assert run_mission(tasks)[0] is Outcome.SUCCEEDED
    assert log == ["then", "after"]


def test_abort_stops_before_the_next_task():
    log = []
    state = SimpleNamespace()
    progress = []
    manager = TaskManager(None, state, progress.append, lambda _msg: None)
    tasks = [Step("a", log, on_run=lambda _s: manager.request_abort()), Step("b", log)]
    outcome, _ = run_mission(tasks, manager)
    assert outcome is Outcome.ABORTED
    assert log == ["a"]
    assert progress[-1].outcome is Outcome.ABORTED


def test_abort_during_the_last_task_reports_aborted():
    log = []
    state = SimpleNamespace()
    progress = []
    manager = TaskManager(None, state, progress.append, lambda _msg: None)
    tasks = [Step("last", log, failures=1, on_run=lambda _s: manager.request_abort())]
    outcome, _ = run_mission(tasks, manager)
    assert outcome is Outcome.ABORTED
    assert progress[-1].outcome is Outcome.ABORTED
