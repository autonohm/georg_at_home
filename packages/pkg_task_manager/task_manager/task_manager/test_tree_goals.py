import asyncio
from typing import Any

from btcpp_ros2_interfaces.action import ExecuteTree

from task_manager.core import Outcome
from task_manager.test_ros_calls import FakeFuture
from task_manager.tree_goals import execute_tree


class DroppedRunner:
    online = True

    def server_is_ready(self) -> bool:
        return self.online

    def send_goal_async(self, _goal: Any) -> FakeFuture:
        self.online = False
        return FakeFuture()


def test_runner_disconnect_releases_run_with_pending_goal() -> None:
    async def verify() -> None:
        goal = ExecuteTree.Goal(target_tree="demo", payload="run")
        outcome, reason = await asyncio.wait_for(
            execute_tree(DroppedRunner(), goal, lambda: False), 0.3
        )
        assert outcome is Outcome.FAILED
        assert "disconnected" in reason

    asyncio.run(verify())
