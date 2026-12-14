"""Connect BehaviorTree.CPP missions to the task manager's worker.

- TreeMissions: ROS Action client for the runner and Action server for leaves.
"""

import asyncio
from pathlib import Path
from threading import Lock

from btcpp_ros2_interfaces.action import ExecuteTree
from georg_task_manager_msgs.action import RunTask
from georg_task_manager_msgs.msg import TaskEvent
from rclpy.action import ActionClient, ActionServer, CancelResponse, GoalResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.task import Future

from .agent_places import Known
from .core import Progress
from .georg import Georg
from .tree_goals import TreeRun, execute_tree
from .tree_tasks import Leaf, LeafState, make_leaf

POLL_S = 0.02


class TreeMissions:
    """Routes a reserved tree run and its leaves through the existing mission worker."""

    def __init__(self, robot: Georg, known: Known) -> None:
        """Create both action endpoints and the event publisher.

        Args:
            robot: Existing ROS clients and mission state.
            known: Places and furniture from the configured map.
        """
        self.robot, self.known = robot, known
        node = robot.node
        self.directory = Path(node.declare_parameter("missions_dir", "/missions").value)
        self.lock = Lock()
        self.current: TreeRun | None = None
        self.events = node.create_publisher(TaskEvent, "task_manager/task_events", 50)
        self.runner = ActionClient(node, ExecuteTree, "mission_runner/run_tree")
        self.tasks = ActionServer(
            node,
            RunTask,
            "task_manager/run_task",
            self.on_execute_task,
            goal_callback=self.on_task_goal,
            cancel_callback=self.on_cancel_task,
        )

    def on_task_goal(self, request: RunTask.Goal) -> GoalResponse:
        """Admit only steps from the currently reserved tree.

        Args:
            request: Task and identity sent by the runner.

        Returns:
            Whether to accept the action goal.
        """
        with self.lock:
            if self._accepts(request):
                return GoalResponse.ACCEPT
        return GoalResponse.REJECT

    def on_cancel_task(self, _goal: ServerGoalHandle) -> CancelResponse:
        """Accept cancellation requested by the tree runner.

        Returns:
            ROS goal cancellation response.
        """
        return CancelResponse.ACCEPT

    async def on_execute_task(self, goal: ServerGoalHandle) -> RunTask.Result:
        """Submit a leaf to the existing asyncio worker and await its terminal result.

        Args:
            goal: Accepted leaf action goal.

        Returns:
            The ROS result with a reason when the step fails.
        """
        try:
            leaf = make_leaf(goal.request, self.known)
            run = self._reserve(goal.request, leaf.resource)
        except ValueError as error:
            goal.abort()
            return RunTask.Result(reason=str(error))
        bridged = Future()
        task = asyncio.run_coroutine_threadsafe(self._execute_leaf(run, leaf, goal), run.loop)
        task.add_done_callback(lambda done: _complete(bridged, done))
        ok, reason = await bridged
        if goal.is_cancel_requested:
            goal.canceled()
        elif ok:
            goal.succeed()
        else:
            goal.abort()
        return RunTask.Result(reason=reason)

    async def run(self, mission_id: str, request_id: str = "") -> Progress:
        """Run a catalog mission as the active request or a child of the RAI request.

        Args:
            mission_id: ID of the XML mission.
            request_id: Parent RAI request ID, if applicable.

        Returns:
            Completion status suitable for mission_status.
        """
        run = TreeRun(mission_id, asyncio.get_running_loop(), request_id)
        with self.lock:
            self.current = run
        try:
            goal = ExecuteTree.Goal(target_tree=mission_id, payload=run.run_id)
            outcome, reason = await execute_tree(
                self.runner, goal, lambda: self.robot.state.abort_requested, run.closing.set
            )
        finally:
            run.closing.set()
            while run.active:
                await asyncio.sleep(POLL_S)
            with self.lock:
                self.current = None
        return Progress("Idle", 0, 0, outcome, reason)

    def _accepts(self, request: RunTask.Goal) -> bool:
        run = self.current
        return bool(
            run
            and run.run_id == request.run_id
            and not run.closing.is_set()
            and not self.robot.state.abort_requested
            and request.step_id
        )

    def _reserve(self, request: RunTask.Goal, resource: str) -> TreeRun:
        with self.lock:
            run = self.current
            if run is None or not self._accepts(request):
                raise ValueError("tree run is no longer active")
            if request.step_id in run.active or (resource and resource in run.active.values()):
                raise ValueError("step or resource is already active")
            run.active[request.step_id] = resource
            return run

    async def _execute_leaf(
        self, run: TreeRun, leaf: Leaf, goal: ServerGoalHandle
    ) -> tuple[bool, str]:
        def canceled() -> bool:
            return (
                goal.is_cancel_requested or run.closing.is_set() or self.robot.state.abort_requested
            )

        state = LeafState(canceled, self.robot.state.map_pose)
        request = goal.request
        event = TaskEvent(
            mission_id=run.mission_id,
            run_id=run.run_id,
            request_id=run.request_id or run.run_id,
            step_id=request.step_id,
            task=leaf.task.name,
        )
        self._publish(event, TaskEvent.STARTED)
        try:
            ok = await leaf.run(self.robot, state)
            status = (
                TaskEvent.CANCELED
                if canceled()
                else TaskEvent.SUCCEEDED
                if ok
                else TaskEvent.FAILED
            )
            event.reason = state.refusal
            self._publish(event, status)
            return status == TaskEvent.SUCCEEDED, event.reason
        finally:
            with self.lock:
                del run.active[request.step_id]

    def _publish(self, event: TaskEvent, status: int) -> None:
        event.stamp = self.robot.node.get_clock().now().to_msg()
        event.state = status
        self.events.publish(event)


def _complete(bridged: Future, done: asyncio.Future) -> None:
    error = done.exception()
    if error is None:
        bridged.set_result(done.result())
    else:
        bridged.set_exception(error)
