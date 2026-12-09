"""Tools of the RAI agent: thin wrappers around the mission tasks, one per L0 capability.

- TOOL_INTERFACES: the ROS interface each tool uses (checked against writable/forbidden)
- check_interfaces: refuses tools that use a forbidden or not writable interface
- AgentTools: the LangChain tools; each runs one task through run_task
"""

from collections.abc import Callable, Iterable
from fnmatch import fnmatch
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool

from .agent_places import Places, nearest_place
from .tasks.base import BaseTask
from .tasks.gestures import go_rest, greet_person, offer_hand
from .tasks.listen import Listen
from .tasks.navigate_place import NavigatePlace
from .tasks.perception import Detect, Locate
from .tasks.speak import Speak
from .tasks.wait import Wait

LANGUAGE = "de"
MAX_WAIT_S = 60.0
GESTURES = {
    "wave": lambda: greet_person("right", "wave"),
    "offer_hand": lambda: offer_hand("right"),
    "rest": go_rest,
}
TOOL_INTERFACES = {
    "navigate_to_place": ("safety/confirm_motion", "navigate_to_pose"),
    "speak": ("speech/speak",),
    "listen": ("audio/listen",),
    "gesture": ("pib_gestures_interface",),
    "detect_objects": ("perception/detect",),
    "locate_object": ("perception/locate_object",),
    "wait": (),
    "finish": (),
}

RunTask = Callable[[BaseTask], bool]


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


class AgentTools:
    """The agent's tools; docstrings are the descriptions the LLM reads."""

    def __init__(self, run_task: RunTask, state: Any, places: Places, result: Any) -> None:
        """Keeps what the tools need.

        Args:
            run_task: Runs one task to its end and returns its success.
            state: Mission state the tasks write (detections, located, refusal).
            places: Places Georg can drive to.
            result: Object whose success and summary the finish tool sets.
        """
        self.run_task = run_task
        self.state = state
        self.places = places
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
        if self.run_task(NavigatePlace(place, self.places[place], "agent")):
            return f"Arrived at {place}."
        return f"Could not reach {place}: {self.state.refusal or 'navigation failed'}. Stopped."

    def speak(self, text: str) -> str:
        """Say a sentence out loud.

        Args:
            text: The sentence, in German.

        Returns:
            Whether it was spoken.
        """
        return "Spoken." if self.run_task(Speak(text, language=LANGUAGE)) else "Speaking failed."

    def listen(self, wait_s: float = 8.0) -> str:
        """Listen for one answer of a person.

        Args:
            wait_s: Seconds to wait for someone to start speaking, at most 60.

        Returns:
            What was heard.
        """
        task = Listen(max_silent_before=min(wait_s, MAX_WAIT_S))
        return f"Heard: {task.text}" if self.run_task(task) else "Heard nothing."

    def gesture(self, name: str) -> str:
        """Make a gesture with the arms.

        Args:
            name: One of wave, offer_hand, rest.

        Returns:
            Whether it was done.
        """
        if name not in GESTURES:
            return f"Unknown gesture '{name}'. Gestures: {', '.join(GESTURES)}."
        return "Done." if self.run_task(GESTURES[name]()) else "Gesture failed."

    def detect_objects(self) -> str:
        """List the objects in view now, each with the nearest place.

        Returns:
            The objects, or that there are none.
        """
        if not self.run_task(Detect()):
            return "Detection failed."
        seen = [
            f"{obj.class_id} near {nearest_place(self.places, obj.x, obj.y)}"
            for obj in self.state.detections
        ]
        return "I see: " + ", ".join(seen) if seen else "I see no objects."

    def locate_object(self, class_id: str) -> str:
        """Search an object in view.

        Args:
            class_id: Object class, e.g. "bottle", "mug", "book".

        Returns:
            Where it is, or that it was not found.
        """
        if not self.run_task(Locate(class_id)):
            return f"No {class_id} found."
        obj = self.state.located
        return f"Found {class_id} near {nearest_place(self.places, obj.x, obj.y)}."

    def wait(self, seconds: float) -> str:
        """Wait a while.

        Args:
            seconds: How long, at most 60.

        Returns:
            Done.
        """
        self.run_task(Wait(min(seconds, MAX_WAIT_S)))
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
