from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from unittest.mock import AsyncMock

from task_manager.agent_missions import mission_tool
from task_manager.core import Outcome, Progress


def test_agent_tool_runs_only_approved_existing_xml(tmp_path: Path) -> None:
    for name in ("approved", "other"):
        (tmp_path / f"{name}.xml").write_text(
            f'<root BTCPP_format="4"><BehaviorTree ID="{name}"><Wait/></BehaviorTree></root>'
        )
    runner = AsyncMock(return_value=Progress("Idle", 0, 0, Outcome.SUCCEEDED, "done"))
    trees = SimpleNamespace(
        directory=tmp_path,
        run=runner,
        robot=SimpleNamespace(state=SimpleNamespace(abort_requested=False)),
    )

    def request_id() -> str:
        return "request"

    approved = [""]
    tool = mission_tool(trees, lambda: approved, Lock(), request_id)
    assert tool.invoke({"mission_id": ""}) == "Available approved missions: none"
    approved.extend(["approved", "missing"])
    assert tool.invoke({"mission_id": "other"}) == "Available approved missions: approved"
    runner.assert_not_awaited()
    assert tool.invoke({"mission_id": "approved"}) == "approved: succeeded. done"
    runner.assert_awaited_once_with("approved", "request")
