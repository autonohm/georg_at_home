"""Execute one XML leaf with the existing Georg tasks and isolated cancellation.

- LeafState: abort flag and navigation state for a single leaf.
- Leaf: binds a typed request to one task and waits for its ROS goals to finish.
- make_leaf: validates input and reuses the existing tasks and safety checks.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import isfinite

from georg_task_manager_msgs.action import RunTask

from .agent_places import Known
from .georg import Georg
from .tasks.base import BaseTask
from .tasks.navigate_place import NavigatePlace, Spot
from .tasks.speak import Speak
from .tasks.wait import Wait
from .tree_goals import StepActions

RESOURCES = {
    RunTask.Goal.NAVIGATE_TO_PLACE: "base",
    RunTask.Goal.SPEAK: "speech",
    RunTask.Goal.WAIT: "",
}


@dataclass
class LeafState:
    """State read by the reused tasks.

    Attributes:
        canceled: Reads the leaf, parent and mission cancellation flags.
        map_pose: Robot pose at the start of the leaf.
        refusal: Safety refusal reason, filled by NavigatePlace.
    """

    canceled: Callable[[], bool]
    map_pose: tuple[float, float, float] | None
    refusal: str = ""

    @property
    def abort_requested(self) -> bool:
        """Whether the leaf should stop."""
        return self.canceled()


@dataclass(frozen=True)
class Leaf:
    """One existing task with the resource it needs.

    Attributes:
        task: Existing Georg task.
        resource: Exclusive resource name, or empty for a wait.
    """

    task: BaseTask
    resource: str

    async def run(self, robot: Georg, state: LeafState) -> bool:
        """Run the task and release its ROS goals only when they are terminal.

        Args:
            robot: Georg's ROS clients.
            state: The leaf's cancellation flag and pose.

        Returns:
            Whether the task succeeded.
        """
        clients = {
            "base": ("nav2_action_client", "spin_client"),
            "speech": ("speak_client",),
        }.get(self.resource, ())
        actions = {name: StepActions(getattr(robot, name)) for name in clients}
        try:
            return not state.abort_requested and await self.task.run(
                replace(robot, **actions), state
            )
        finally:
            for action in actions.values():
                await action.finish()


def make_leaf(request: RunTask.Goal, known: Known) -> Leaf:
    """Check a request and construct its existing task.

    Args:
        request: Arguments received from the behavior tree.
        known: Places and furniture from the current world map.

    Returns:
        The task and the resource it may occupy.

    Raises:
        ValueError: If the task type or arguments are invalid.
    """
    kind = request.task_type
    if kind == RunTask.Goal.NAVIGATE_TO_PLACE and request.place in known.places:
        place = request.place
        spot = Spot(place, known.places[place], known.look_at.get(place))
        return Leaf(NavigatePlace(spot, "mission"), RESOURCES[kind])
    if kind == RunTask.Goal.SPEAK and request.text.strip():
        return Leaf(Speak(request.text), RESOURCES[kind])
    if kind == RunTask.Goal.WAIT and isfinite(request.seconds) and request.seconds >= 0:
        return Leaf(Wait(request.seconds), RESOURCES[kind])
    raise ValueError(f"invalid arguments for task type {kind}")
