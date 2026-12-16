"""Tools of the RAI agent: thin wrappers that call Georg's capabilities directly.

Motion safety sits at the motors (pkg_safety), so the tools need no approval step; a refusal
of pkg_safety comes back as the reason why Georg did not move.

- TOOL_INTERFACES: the ROS interface each tool uses (checked against writable/forbidden)
- check_interfaces: refuses tools that use a forbidden or not writable interface
- AgentTools: the LangChain tools (seeing tools in agent_tools_seeing.py)
"""

from collections.abc import Iterable
from fnmatch import fnmatch
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool

from .agent_tools_seeing import SeeingTools
from .core_places import Known, place_goal

LANGUAGE = "de"
MAX_WAIT_S = 60.0
GESTURES = {  # tool name -> pib gesture, side, mode
    "wave": ("greet_person", "right", "wave"),
    "offer_hand": ("offer_hand", "right", "horizontal_hand"),
    "rest": ("go_rest", "", "arms_down"),
}
TOOL_INTERFACES = {
    "navigate_to_place": ("navigate_to_pose", "spin"),
    "speak": ("speech/speak",),
    "listen": ("audio/listen",),
    "gesture": ("pib_gestures_interface",),
    "detect_objects": ("perception/detect",),
    "locate_object": ("perception/locate_object",),
    "look_around": ("spin", "perception/list_objects"),
    "find_object": ("perception/list_objects",),
    "wait": (),
    "finish": (),
}


def check_interfaces(
    interfaces: Iterable[str], writable: Iterable[str], forbidden: Iterable[str]
) -> None:
    """Makes sure the tools touch only writable, never forbidden interfaces.

    Args:
        interfaces: Interfaces the tools use.
        writable: Interfaces the agent may use.
        forbidden: Patterns (fnmatch) the agent must never use, e.g. "cmd_vel", "sim/*".

    Raises:
        ValueError: If an interface is forbidden or not writable.
    """
    writable, forbidden = set(writable), list(forbidden)
    for name in interfaces:
        if any(fnmatch(name, pattern) for pattern in forbidden):
            raise ValueError(f"agent tool uses forbidden interface {name}")
        if name not in writable:
            raise ValueError(f"agent tool uses {name}, which is not writable")


class AgentTools(SeeingTools):
    """The agent's tools; docstrings are the descriptions the LLM reads."""

    def __init__(self, run_step: Any, robot: Any, perception: Any, known: Known, result: Any):
        """Keeps what the tools need.

        Args:
            run_step: AgentRunner.run_step: runs one call and reports it.
            robot: Georg: speech, gestures, driving, pose and safety refusals.
            perception: Perception: detect, locate, list_objects.
            known: Places Georg can drive to and the object classes.
            result: Object whose success and summary the finish tool sets.
        """
        self.run_step = run_step
        self.robot = robot
        self.perception = perception
        self.places = known.places
        self.object_classes = known.object_classes
        self.look_at = known.look_at
        self.result = result

    def tools(self) -> list[BaseTool]:
        """Creates one LangChain tool per entry of TOOL_INTERFACES.

        Returns:
            The tools.
        """
        return [
            StructuredTool.from_function(getattr(self, name), parse_docstring=True)
            for name in TOOL_INTERFACES
        ]

    def navigate_to_place(self, place: str) -> str:
        """Drive to a known place of the map.

        Args:
            place: Name of a known place, e.g. "Esstisch".

        Returns:
            Arrived, or why Georg did not get there.
        """
        if place not in self.places:
            names = ", ".join(self.places)
            return (
                f"Unknown place '{place}', nothing moved. Known places: {names}. Do not drive"
                " to another place instead: tell the person and finish with success=false."
            )
        position, look_at = self.places[place], self.look_at.get(place)
        goal, turn = place_goal(self.robot.state.map_pose, position, look_at)
        start = self.robot.now_s()
        if not self.run_step(f"DriveTo({place})", lambda: self.robot.drive(goal)):
            reason = self.robot.refusal_since(start) or "navigation failed"
            return f"Could not reach {place}: {reason}. Stopped."
        # a narrow spot may have no room to turn to the furniture: tried, not required
        if turn:
            self.run_step("Spin", lambda: self.robot.spin(turn))
        return f"Arrived at {place}."

    def speak(self, text: str) -> str:
        """Say a sentence out loud.

        Args:
            text: The sentence, in German.

        Returns:
            Whether it was spoken.
        """
        spoken = self.run_step("Speak", lambda: self.robot.speak(text, LANGUAGE))
        return "Spoken." if spoken else "Speaking failed."

    def listen(self, wait_s: float = 8.0) -> str:
        """Listen for one answer of a person.

        Args:
            wait_s: Seconds to wait for someone to start speaking, at most 60.

        Returns:
            What was heard.
        """
        heard = self.run_step("Listen", lambda: self.robot.listen(min(wait_s, MAX_WAIT_S)))
        return f"Heard: {heard}" if heard else "Heard nothing."

    def gesture(self, name: str) -> str:
        """Make a gesture with the arms.

        Args:
            name: One of wave, offer_hand, rest.

        Returns:
            Whether it was done.
        """
        if name not in GESTURES:
            return f"Unknown gesture '{name}'. Gestures: {', '.join(GESTURES)}."
        done = self.run_step(f"Gesture({name})", lambda: self.robot.gesture(*GESTURES[name]))
        return "Done." if done else "Gesture failed."

    def wait(self, seconds: float) -> str:
        """Wait a while.

        Args:
            seconds: How long, at most 60.

        Returns:
            Done.
        """
        self.run_step("Wait", lambda: self.robot.wait(min(seconds, MAX_WAIT_S)))
        return "Waited."

    def finish(self, success: bool, summary: str) -> str:
        """End the task. Always call this last.

        Args:
            success: False if the task could not be done.
            summary: One sentence: what was done, or why not.

        Returns:
            Done.
        """
        self.result.success, self.result.summary = success, summary
        return "Finished."
