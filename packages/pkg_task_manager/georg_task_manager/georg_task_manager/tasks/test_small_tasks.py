"""Tests for Wait, Remember, If and NavigatePose's goal (no ROS)."""

import asyncio
from types import SimpleNamespace

from georg_task_manager.tasks.branch import If
from georg_task_manager.tasks.navigate_pose import resolve_pose
from georg_task_manager.tasks.remember import Remember
from georg_task_manager.tasks.wait import Wait, wait_until


class FakeClock:
    """Node clock stand-in that advances 0.1 s per reading."""

    def __init__(self):
        self.ns = 0

    def now(self):
        self.ns += 100_000_000
        return SimpleNamespace(nanoseconds=self.ns)


def robot():
    node = SimpleNamespace(
        get_clock=FakeClock, get_logger=lambda: SimpleNamespace(info=print, warning=print)
    )
    return SimpleNamespace(node=node)


def run(task, state):
    return asyncio.run(task.run(robot(), state))


def test_wait_until_returns_when_the_condition_holds_or_time_is_up():
    state = SimpleNamespace(abort_requested=False)
    calls = []
    assert asyncio.run(
        wait_until(FakeClock(), lambda: len(calls) > 2 or calls.append(1), 5.0, state, 0)
    )
    assert not asyncio.run(wait_until(FakeClock(), lambda: False, 1.0, state, 0))


def test_wait_succeeds_after_the_time_and_fails_on_abort():
    assert run(Wait(0.5, poll_s=0), SimpleNamespace(abort_requested=False))
    assert not run(Wait(0.5, poll_s=0), SimpleNamespace(abort_requested=True))


def test_remember_calls_the_function_with_the_state():
    state = SimpleNamespace(seen=None)
    assert run(Remember(lambda s: setattr(s, "seen", "yes")), state)
    assert state.seen == "yes"


def test_if_chooses_the_branch_when_it_runs():
    branch = If(lambda s: s.flag, then=["a"], otherwise=["b"])
    run(branch, SimpleNamespace(flag=False))
    assert branch.branch == ["b"]


def test_resolve_pose_takes_a_tuple_or_a_function_of_the_state():
    state = SimpleNamespace(map_pose=(1.0, 2.0, 30.0))
    assert resolve_pose((1, 2, 3), state) == (1.0, 2.0, 3.0)
    assert resolve_pose(lambda s: (s.map_pose[0], s.map_pose[1], s.map_pose[2] + 90), state) == (
        1.0,
        2.0,
        120.0,
    )
