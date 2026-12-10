"""rai_bench tasks for Georg: the real whoami and tools, tasks answered by a fake world.

- FakeTasks: runs the agent's tasks against a FakeWorld instead of ROS
- ParsedArgsSubTask: checks a call after the tool's own argument parsing
- GeorgTask: one bench case as a rai_bench Task
- make_tasks: all bench cases as tasks, each with its own fresh world
"""

from types import SimpleNamespace
from typing import Any

from langchain_core.tools import BaseTool
from pydantic import ValidationError
from rai_bench.tool_calling_agent.interfaces import SubTaskValidationError, Task, TaskArgs
from rai_bench.tool_calling_agent.subtasks import CheckArgsToolCallSubTask
from rai_bench.tool_calling_agent.validators import OrderedCallsValidator

from georg_task_manager.agent_places import Known
from georg_task_manager.agent_prompt import whoami
from georg_task_manager.agent_run import Finish
from georg_task_manager.agent_tools import GESTURES, AgentTools
from georg_task_manager.tasks.listen import Listen
from georg_task_manager.tasks.look_around import LookAround
from georg_task_manager.tasks.navigate_place import NavigatePlace
from georg_task_manager.tasks.perception import Detect, ListObjects, Locate, SeenObject

from .core import BenchCase, ExpectedCall, FakeWorld, Thing

TASK_TYPE = "georg"  # task type column in the rai_bench results
VIEW_RADIUS_M = 2.0  # like the sim camera at a place: the furniture and what lies on it


class FakeTasks:
    """Answers the agent's tasks from a FakeWorld; speaking, gestures and waiting just succeed."""

    def __init__(self, world: FakeWorld, state: Any) -> None:
        """Connects the world with the state the tools read.

        Args:
            world: Where Georg is and what there is.
            state: Mission state the tools read (detections, located, remembered, ...).
        """
        self.world = world
        self.state = state

    def run(self, task: Any) -> bool:
        """Runs one task like the sim would.

        Args:
            task: Task the tool built.

        Returns:
            Success of the task; Listen hears nothing, Locate fails if nothing is in view.
        """
        if isinstance(task, NavigatePlace):
            self.world.drive_to(task.spot.position)
        elif isinstance(task, Detect):
            self.state.detections = [_seen(thing) for thing in self.world.in_view()]
        elif isinstance(task, LookAround):
            self.state.turn_started_s = float(self.world.look())
        elif isinstance(task, ListObjects):
            recalled = self.world.recall(tuple(task.class_ids))
            self.state.remembered = [_seen(thing, look) for thing, look in recalled]
        elif isinstance(task, Locate):
            return self._locate(task.goal.class_id)
        return not isinstance(task, Listen)

    def _locate(self, class_id: str) -> bool:
        found = [thing for thing in self.world.in_view() if thing.class_id == class_id]
        self.state.located = _seen(found[0]) if found else None
        return bool(found)


class ParsedArgsSubTask(CheckArgsToolCallSubTask):
    """Checks a call with the arguments the tool gets after parsing, e.g. "true" -> True.

    The agent's runtime parses every call with the tool's schema, so a model that sends
    "true" for a bool does what was asked; rai_bench alone would compare the raw text.
    """

    def __init__(self, call: ExpectedCall, tools: dict[str, BaseTool]) -> None:
        """Stores the expected call and the tools that parse calls.

        Args:
            call: Expected tool, exact and free arguments.
            tools: Tool name -> tool, for parsing.
        """
        super().__init__(call.tool, dict(call.args), {name: None for name in call.free})
        self.tools = tools

    def validate(self, tool_call: Any) -> bool:
        """Parses the call's arguments with its tool, then compares like rai_bench.

        Args:
            tool_call: Call of the model (name, args).

        Returns:
            True if name and parsed arguments match.

        Raises:
            SubTaskValidationError: If the arguments do not parse or do not match.
        """
        tool = self.tools.get(tool_call["name"])
        if tool is not None:
            try:
                parsed = tool.args_schema.model_validate(tool_call["args"])
            except ValidationError as error:
                raise SubTaskValidationError(f"{tool_call['name']}: {error}") from error
            tool_call = {**tool_call, "args": parsed.model_dump(exclude_unset=True)}
        return super().validate(tool_call)


class GeorgTask(Task):
    """One bench case: Georg's system prompt and tools, checked call by call in order."""

    complexity = "easy"

    def __init__(self, case: BenchCase, known: Known, world: FakeWorld) -> None:
        """Builds the tools on a fresh state.

        Args:
            case: Instruction and expected calls.
            known: Places and object classes, as on the robot.
            world: Fresh world for this case only.
        """
        state = SimpleNamespace(
            abort_requested=False,
            refusal="",
            detections=[],
            located=None,
            remembered=[],
            turn_started_s=0.0,
        )
        self._tools = AgentTools(FakeTasks(world, state).run, state, known, Finish()).tools()
        by_name = {tool.name: tool for tool in self._tools}
        subtasks = [ParsedArgsSubTask(call, by_name) for call in case.calls]
        validators = [OrderedCallsValidator(subtasks)]
        super().__init__(validators, TaskArgs(extra_tool_calls=case.extra_calls))
        self.complexity = case.complexity
        self.case = case
        self._system_prompt = whoami(known, GESTURES)

    @property
    def available_tools(self) -> list[BaseTool]:
        """Georg's agent tools."""
        return self._tools

    @property
    def optional_tool_calls_number(self) -> int:
        """Calls allowed besides the expected and extra ones: none."""
        return 0

    @property
    def type(self) -> str:
        """Task type for the results."""
        return TASK_TYPE

    def get_base_prompt(self) -> str:
        """The instruction; names the case in the results."""
        return self.case.instruction

    def get_system_prompt(self) -> str:
        """Georg's whoami."""
        return self._system_prompt

    def get_prompt(self) -> str:
        """The instruction of the case."""
        return self.case.instruction


def make_tasks(
    cases: list[BenchCase], known: Known, things: list[Thing], start: tuple[float, float]
) -> list[GeorgTask]:
    """Builds one task per case, each with its own world.

    Args:
        cases: Bench cases.
        known: Places and object classes.
        things: Objects of the world.
        start: Where Georg stands at the start, x, y [m].

    Returns:
        The tasks in case order.
    """
    return [GeorgTask(case, known, FakeWorld(things, start, VIEW_RADIUS_M)) for case in cases]


def _seen(thing: Thing, look: int = 0) -> SeenObject:
    return SeenObject(thing.class_id, thing.x, thing.y, float(look))
