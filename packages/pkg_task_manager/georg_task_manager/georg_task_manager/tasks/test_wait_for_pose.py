"""Tests for WaitForPose without ROS: the state object stands in for Georg's state."""

import asyncio
from types import SimpleNamespace

from georg_task_manager.tasks.wait_for_pose import WaitForPose


def run_with_pose_after(delay_s, task, abort=False):
    state = SimpleNamespace(map_pose=None, abort_requested=abort)

    async def run():
        asyncio.get_running_loop().call_later(delay_s, setattr, state, "map_pose", (1.0, 2.0, 0.0))
        return await task.run(None, state)

    return asyncio.run(run())


def test_returns_true_when_pose_arrives():
    assert run_with_pose_after(0.1, WaitForPose(timeout_s=2.0)) is True


def test_returns_false_after_timeout():
    assert run_with_pose_after(5.0, WaitForPose(timeout_s=0.2)) is False


def test_returns_false_when_aborted():
    assert run_with_pose_after(5.0, WaitForPose(timeout_s=2.0), abort=True) is False
