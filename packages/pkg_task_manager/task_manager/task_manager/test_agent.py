"""Tests for the agent with a scripted fake LLM and a fake Georg (no ROS, no Ollama)."""

import asyncio
from types import SimpleNamespace

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from rai.agents.langchain.core import create_react_runnable

from task_manager.agent_prompt import whoami
from task_manager.agent_run import AgentRunner, outcome_of
from task_manager.agent_tools import TOOL_INTERFACES, AgentTools, check_interfaces
from task_manager.core import Outcome
from task_manager.core_places import Known
from task_manager.georg_perception import SeenObject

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


class FakeGeorg:
    """Records the calls; drive fails with a safety refusal if refuse is set."""

    def __init__(self, refuse: str = "", clock_s: float = 0.0):
        self.state = SimpleNamespace(abort_requested=False, map_pose=None)
        self.calls = []
        self.refuse = refuse
        self.clock_s = clock_s

    async def drive(self, pose):
        self.calls.append(("drive", pose))
        return not self.refuse

    async def spin(self, angle_rad):
        self.calls.append(("spin", angle_rad))
        return True

    async def speak(self, text, _language=""):
        self.calls.append(("speak", text))
        return True

    def refusal_since(self, _start_s):
        return self.refuse

    def now_s(self):
        return self.clock_s


class FakePerception:
    """Returns the remembered objects."""

    def __init__(self, remembered=()):
        self.remembered = list(remembered)

    async def list_objects(self, class_ids=()):
        return [obj for obj in self.remembered if not class_ids or obj.class_id in class_ids]


def _call(name: str, **args) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": name}])


def _agent(replies, robot=None):
    """Runner, Georg, the reports and the runnable."""
    robot = robot or FakeGeorg()
    reports = []
    runner = AgentRunner(robot.state, reports.append, lambda _line: None)
    tools = AgentTools(runner.run_step, robot, FakePerception(), KNOWN, runner.finish).tools()
    agent = create_react_runnable(FakeLLM(replies=replies), tools, "test")
    return runner, robot, reports, agent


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
    runner, robot, reports, agent = _agent(
        [
            _call("navigate_to_place", place="Esstisch"),
            _call("speak", text="Hallo"),
            _call("finish", success=True, summary="done"),
            AIMessage("ok"),
        ]
    )
    assert runner.run(agent, "Fahr zum Tisch", 20) == Outcome.SUCCEEDED
    assert robot.calls == [("drive", (0.55, 2.65, 0.0)), ("speak", "Hallo")]
    assert [r.task for r in reports[:2]] == ["DriveTo(Esstisch)", "Speak"]
    assert (reports[-1].outcome, reports[-1].message) == (Outcome.SUCCEEDED, "done")


def test_unknown_place_moves_nothing_and_fails_without_finish():
    runner, robot, reports, agent = _agent(
        [_call("navigate_to_place", place="Bad"), AIMessage("Bad kenne ich nicht.")]
    )
    assert runner.run(agent, "Fahr ins Bad", 20) == Outcome.FAILED
    assert not robot.calls
    assert reports[-1].message == "Bad kenne ich nicht."


def test_a_safety_refusal_is_the_reason_the_drive_failed():
    robot = FakeGeorg(refuse="operator does not hold enable")
    answer = AgentTools(lambda _n, step: _run(step), robot, None, KNOWN, None).navigate_to_place(
        "Eingang"
    )
    assert answer == "Could not reach Eingang: operator does not hold enable. Stopped."


def test_run_step_reports_each_step_and_refuses_after_abort():
    state = SimpleNamespace(abort_requested=False)
    reports = []
    runner = AgentRunner(state, reports.append, lambda _line: None)

    async def ok():
        return True

    assert runner.run_step("Ok", ok)
    assert (reports[0].task, reports[0].step) == ("Ok", 1)
    state.abort_requested = True
    assert runner.run_step("Ok", ok) is None


def test_outcome_needs_finish_success():
    assert outcome_of(False, None) == Outcome.FAILED
    assert outcome_of(False, True) == Outcome.SUCCEEDED
    assert outcome_of(True, True) == Outcome.ABORTED


def test_find_object_names_the_place_or_says_how_to_search():
    bottle = SeenObject("bottle", 0.6, 2.6, 5.0)
    assert "bottle near Esstisch (0.6, 2.6)" in _seeing([bottle]).find_object("bottle")
    assert "look_around" in _seeing([]).find_object("bottle")
    assert "English names: bottle, mug" in _seeing([bottle]).find_object("Flasche")


def test_look_around_reports_only_what_was_seen_during_the_turn():
    old, new = SeenObject("mug", 1.6, 0.7, 5.0), SeenObject("bottle", 0.6, 2.6, 12.0)
    answer = _seeing([new, old], clock_s=10.0).look_around()
    assert answer == "Turned around. Seen: bottle near Esstisch (0.6, 2.6)."


def _seeing(remembered, clock_s=0.0):
    robot = FakeGeorg(clock_s=clock_s)
    return AgentTools(lambda _n, step: _run(step), robot, FakePerception(remembered), KNOWN, None)


def _run(step):
    return asyncio.run(step())
