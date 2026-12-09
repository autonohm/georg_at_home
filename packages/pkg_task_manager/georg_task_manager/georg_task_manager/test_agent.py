"""Tests for the agent core with a scripted fake LLM (no ROS, no Ollama)."""

from types import SimpleNamespace

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from rai.agents.langchain.core import create_react_runnable

from georg_task_manager.agent_places import (
    Known,
    furniture_centres,
    landmarks,
    nearest_place,
    places_from_world,
)
from georg_task_manager.agent_prompt import whoami
from georg_task_manager.agent_run import AgentRunner, outcome_of
from georg_task_manager.agent_tools import TOOL_INTERFACES, AgentTools, check_interfaces
from georg_task_manager.task_manager import Outcome
from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.perception import SeenObject

PLACES = {"Eingang": (1.6, 0.65), "Esstisch": (0.55, 2.65)}
KNOWN = Known(PLACES, ("bottle", "mug"), {})
WRITABLE = [name for names in TOOL_INTERFACES.values() for name in names]


class FakeLLM(BaseChatModel):
    """Answers with the scripted messages, one per call."""

    replies: list

    def bind_tools(self, _tools, **_kwargs):  # the replies are scripted
        return self

    def _generate(self, *_args, **_kwargs):
        return ChatResult(generations=[ChatGeneration(message=self.replies.pop(0))])

    @property
    def _llm_type(self) -> str:
        return "fake"


def _call(name: str, **args) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": name}])


def _agent(replies, abort_on=None):
    """Runner, tasks run so far and the runnable; abort_on aborts when that task runs."""
    state = SimpleNamespace(abort_requested=False, refusal="", detections=[], located=None)
    reports = []
    runner = AgentRunner(None, state, reports.append, lambda _line: None)
    ran = []

    def run_task(task):
        ran.append(task.name)
        state.abort_requested = task.name == abort_on
        return not state.abort_requested

    tools = AgentTools(run_task, state, KNOWN, runner.finish).tools()
    return runner, ran, reports, create_react_runnable(FakeLLM(replies=replies), tools, "test")


def test_places_from_world_keeps_only_places():
    world = {"objects": {"Sofa": {"type": "place", "position": [1, 2]}, "S": {"type": "sim_start"}}}
    assert places_from_world(world) == {"Sofa": (1.0, 2.0)}
    world["polygons"] = [{"name": "Sofa", "points": [[0, 0], [2, 0], [2, 1], [0, 1]]}]
    assert furniture_centres(world, {"Sofa": (1.0, 2.0)}) == {"Sofa": (1.0, 0.5)}


def test_objects_are_named_by_the_furniture_they_lie_on():
    places = {"Esstisch": (0.55, 2.65), "Person_Kueche": (2.85, 2.1)}
    table = {"Esstisch": (1.7, 2.65)}
    assert nearest_place(places, 2.04, 2.45) == "Person_Kueche"
    assert nearest_place(landmarks(places, table), 2.04, 2.45) == "Esstisch"
    assert nearest_place(PLACES, 0.5, 2.5) == "Esstisch"


def test_whoami_names_places_and_tables():
    text = whoami(KNOWN, ["wave"])
    assert "Eingang, Esstisch" in text
    assert "A table is one of: Esstisch" in text
    assert "find_object and locate_object): bottle, mug." in text


def test_check_interfaces_refuses_forbidden_and_unlisted():
    check_interfaces(WRITABLE, WRITABLE, ["cmd_vel", "sim/*"])
    with pytest.raises(ValueError, match="forbidden"):
        check_interfaces(["sim/reset"], ["sim/reset"], ["sim/*"])
    with pytest.raises(ValueError, match="not writable"):
        check_interfaces(["cmd_vel"], [], [])


def test_run_drives_speaks_and_succeeds():
    runner, ran, reports, agent = _agent(
        [
            _call("navigate_to_place", place="Esstisch"),
            _call("speak", text="Hallo"),
            _call("finish", success=True, summary="done"),
            AIMessage("ok"),
        ]
    )
    assert runner.run(agent, "Fahr zum Tisch", 20) == Outcome.SUCCEEDED
    assert ran == ["NavigatePlace(Esstisch)", "Speak"]
    assert (reports[-1].outcome, reports[-1].message) == (Outcome.SUCCEEDED, "done")


def test_unknown_place_moves_nothing_and_fails_without_finish():
    runner, ran, reports, agent = _agent(
        [_call("navigate_to_place", place="Bad"), AIMessage("Bad kenne ich nicht.")]
    )
    assert runner.run(agent, "Fahr ins Bad", 20) == Outcome.FAILED
    assert not ran
    assert reports[-1].message == "Bad kenne ich nicht."


def test_abort_during_a_tool_stops_the_run():
    replies = [_call("navigate_to_place", place="Eingang"), _call("speak", text="x")]
    runner, ran, reports, agent = _agent(replies, abort_on="NavigatePlace(Eingang)")
    assert runner.run(agent, "Geh zur Tür", 20) == Outcome.ABORTED
    assert ran == ["NavigatePlace(Eingang)"]
    assert reports[-1].outcome == Outcome.ABORTED


def test_run_task_reports_each_step_and_refuses_after_abort():
    class Ok(BaseTask):
        async def run(self, robot, state):
            return True

    state = SimpleNamespace(abort_requested=False)
    reports = []
    runner = AgentRunner(None, state, reports.append, lambda _line: None)
    assert runner.run_task(Ok("Ok"))
    assert (reports[0].task, reports[0].step) == ("Ok", 1)
    state.abort_requested = True
    assert not runner.run_task(Ok("Ok"))


def test_outcome_needs_finish_success():
    assert outcome_of(False, None) == Outcome.FAILED
    assert outcome_of(False, True) == Outcome.SUCCEEDED
    assert outcome_of(True, True) == Outcome.ABORTED


def _tools_with(remembered, turn_started_s=0.0):
    state = SimpleNamespace(abort_requested=False, refusal="", remembered=[], turn_started_s=0.0)

    def run_task(task):
        if task.name == "LookAround":
            state.turn_started_s = turn_started_s
        if task.name == "ListObjects":
            state.remembered = list(remembered)
        return True

    return AgentTools(run_task, state, KNOWN, None)


def test_find_object_names_the_place_or_says_how_to_search():
    bottle = SeenObject("bottle", 0.6, 2.6, 5.0)
    assert "bottle near Esstisch (0.6, 2.6)" in _tools_with([bottle]).find_object("bottle")
    assert "look_around" in _tools_with([]).find_object("bottle")
    assert "English names: bottle, mug" in _tools_with([bottle]).find_object("Flasche")


def test_look_around_reports_only_what_was_seen_during_the_turn():
    old, new = SeenObject("mug", 1.6, 0.7, 5.0), SeenObject("bottle", 0.6, 2.6, 12.0)
    answer = _tools_with([new, old], turn_started_s=10.0).look_around()
    assert answer == "Turned around. Seen: bottle near Esstisch (0.6, 2.6)."
