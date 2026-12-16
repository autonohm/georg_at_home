"""Start XML missions on the mission runner and wait for their end.

- TreeMissions: ExecuteTree client for mission_runner/run_tree
"""

import json
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

from btcpp_ros2_interfaces.action import ExecuteTree
from rclpy.action import ActionClient
from rclpy.node import Node

from .core import Progress
from .tree_goals import execute_tree


class TreeMissions:
    """Runs one mission file of the catalog at a time through the runner."""

    def __init__(self, node: Node, canceled: Callable[[], bool]) -> None:
        """Creates the runner client.

        Args:
            node: Task manager node with the missions_dir parameter.
            canceled: Returns True when the current run is cancelled.
        """
        self.directory = Path(node.declare_parameter("missions_dir", "/missions").value)
        self.canceled = canceled
        self.runner = ActionClient(node, ExecuteTree, "mission_runner/run_tree")

    async def run(self, mission_id: str, request_id: str = "") -> Progress:
        """Run a mission as its own request or as a child of an RAI request.

        Args:
            mission_id: ID of the XML mission.
            request_id: Parent RAI request ID, if applicable.

        Returns:
            Completion status for mission_status.
        """
        payload = json.dumps({"run_id": uuid4().hex, "request_id": request_id})
        goal = ExecuteTree.Goal(target_tree=mission_id, payload=payload)
        outcome, reason = await execute_tree(self.runner, goal, self.canceled)
        return Progress("Idle", 0, 0, outcome, reason)
