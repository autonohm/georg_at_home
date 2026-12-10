"""Tests of the rai_bench tasks: fake world answers and validation of tool calls."""

from evaluation.bench_tasks import make_tasks
from evaluation.core import BenchCase, ExpectedCall, Thing
from georg_task_manager.agent_places import Known

KNOWN = Known({"Esstisch": (0.5, 2.6), "Sofa": (3.0, 7.0)}, ("bottle", "mug"), {})
THINGS = [Thing("bottle", 1.3, 2.65), Thing("mug", 3.5, 7.2)]
CASE = BenchCase(
    "Fahr zum Esstisch und sag, was du siehst",
    (
        ExpectedCall("navigate_to_place", {"place": "Esstisch"}),
        ExpectedCall("detect_objects"),
        ExpectedCall("finish", {"success": True}, ("summary",)),
    ),
    "medium",
    1,
)


def _call(name, **args):
    return {"name": name, "args": args, "id": name, "type": "tool_call"}


def test_tools_answer_from_the_fake_world():
    (task,) = make_tasks([CASE], KNOWN, THINGS, (3.0, 7.0))
    tools = {tool.name: tool for tool in task.available_tools}
    assert "bottle" not in tools["detect_objects"].invoke({})
    assert tools["navigate_to_place"].invoke({"place": "Esstisch"}).startswith("Arrived")
    assert "bottle near Esstisch" in tools["detect_objects"].invoke({})
    assert "Turned around" in tools["look_around"].invoke({})
    assert "bottle seen" in tools["find_object"].invoke({"class_id": "bottle"})
    assert "Heard nothing" in tools["listen"].invoke({})


def test_expected_calls_pass_in_order_with_free_arguments():
    (task,) = make_tasks([CASE], KNOWN, THINGS, (3.0, 7.0))
    calls = [
        _call("navigate_to_place", place="Esstisch"),
        _call("detect_objects"),
        _call("finish", success=True, summary="Eine Flasche."),
    ]
    assert task.validate(calls) == 1.0
    assert task.get_prompt() == CASE.instruction
    assert "Esstisch" in task.get_system_prompt()


def test_a_wrong_place_or_too_many_calls_fail():
    (task,) = make_tasks([CASE], KNOWN, THINGS, (3.0, 7.0))
    wrong = [_call("navigate_to_place", place="Sofa"), _call("detect_objects")]
    assert task.validate(wrong + [_call("finish", success=True, summary="")]) == 0.0
    extra = [_call("speak", text="Hallo"), _call("wait", seconds=1.0)]
    late = extra + [_call("navigate_to_place", place="Esstisch"), _call("detect_objects")]
    assert task.validate(late + [_call("finish", success=True, summary="")]) == 0.0


def test_arguments_count_as_the_tool_parses_them():
    (task,) = make_tasks([CASE], KNOWN, THINGS, (3.0, 7.0))
    calls = [
        _call("navigate_to_place", place="Esstisch"),
        _call("detect_objects"),
        _call("finish", success="true", summary="Eine Flasche."),
    ]
    assert task.validate(calls) == 1.0
    broken = calls[:2] + [_call("finish", success="vielleicht", summary="")]
    assert task.validate(broken) == 0.0
