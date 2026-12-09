"""Task that lets Georg say a text through pkg_pib_bridge (action speech/speak).

- Speak: task that sends the text and waits until it is spoken
- resolve_text: the text of the task, fixed or computed from the mission state
- speak_goal: builds the Speak goal
"""

from typing import Any, Callable

from georg_speech_msgs.action import Speak as SpeakAction

from .base import BaseTask
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result

DEFAULT_LANGUAGE = "en"  # the missions are written in English
SPEAK_TIMEOUT_S = 60.0  # long sentences take a while on the robot

Text = str | Callable[[Any], Any]


class Speak(BaseTask):
    """Says a fixed text or one computed when the task runs."""

    def __init__(
        self,
        text: Text,
        priority: TaskPriority = TaskPriority.LOW,
        language: str = DEFAULT_LANGUAGE,
    ):
        """Stores the text.

        Args:
            text: Text, or a function of the mission state that returns it.
            priority: What a failure means for the mission.
            language: Language of the text, e.g. "en".
        """
        super().__init__("Speak", priority)
        self.text = text
        self.language = language

    async def run(self, robot: Any, state: Any) -> bool:
        """Sends the text to speech/speak and waits until it is spoken.

        Args:
            robot: Georg with node and speak_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if the bridge reports success; False for an empty text.
        """
        text = resolve_text(self.text, state)
        if not text:
            robot.node.get_logger().warning("Speak: nothing to say")
            return False
        robot.node.get_logger().info(f"Speak: {text}")
        result = await wait_for_action_result(
            robot.speak_client,
            speak_goal(text, self.language),
            timeout=SPEAK_TIMEOUT_S,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        return result is not None and result.success


def resolve_text(text: Text, state: Any) -> str:
    """Returns the text to say, computed from the state if it is a function.

    Args:
        text: Text, or a function of the mission state.
        state: Mission state passed to the function.

    Returns:
        The stripped text; empty if the function returned None.
    """
    value = text(state) if callable(text) else text
    return "" if value is None else str(value).strip()


def speak_goal(text: str, language: str) -> SpeakAction.Goal:
    """Builds the goal for speech/speak.

    Args:
        text: Text to say.
        language: Language of the text; the voice is the bridge's default.

    Returns:
        The goal.
    """
    return SpeakAction.Goal(text=text, language=language)
