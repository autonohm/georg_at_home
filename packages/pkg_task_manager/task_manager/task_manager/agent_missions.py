"""Create the optional RAI tool for approved XML missions."""

import asyncio
from collections.abc import Callable, Collection
from contextlib import AbstractContextManager

from langchain_core.tools import StructuredTool

from .core_missions import xml_missions
from .mission_selector import MISSIONS
from .tree_mission import TreeMissions


def mission_tool(
    trees: TreeMissions,
    approved: Callable[[], Collection[str]],
    tool_lock: AbstractContextManager,
    request_id: Callable[[], str],
) -> StructuredTool:
    """Expose the current XML catalog through the operator's allowlist.

    Args:
        trees: Shares the agent's mission worker with the behavior-tree runner.
        approved: Reads the mission IDs the operator currently allows RAI to start.
        tool_lock: Serializes this mission with the agent's other tools.
        request_id: Returns the active parent RAI request ID.

    Returns:
        The LangChain tool for discovering and starting approved missions.
    """

    def run_mission(mission_id: str = "") -> str:
        """Execute an approved mission or list the available approved mission IDs.

        Args:
            mission_id: Exact mission ID, or empty to list available missions.

        Returns:
            Available IDs, or the execution outcome and reason.
        """
        catalog, _ = xml_missions(trees.directory, MISSIONS)
        available = set(approved()) & catalog.keys()
        if mission_id not in available:
            return f"Available approved missions: {', '.join(sorted(available)) or 'none'}"
        with tool_lock:
            if trees.robot.state.abort_requested:
                return "The agent request was canceled."
            progress = asyncio.run(trees.run(mission_id, request_id()))
        return f"{mission_id}: {progress.outcome.value}. {progress.message}"

    return StructuredTool.from_function(run_mission, parse_docstring=True)
