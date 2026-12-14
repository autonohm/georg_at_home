"""Task that waits for one utterance through pkg_pib_bridge (action audio/listen).

- Listen: task that records speech and keeps the recognised text
- listen_goal: builds the Listen goal for speech
- extract_name: the name in answers like "my name is Anna"
"""

import re
from typing import Any

from georg_speech_msgs.action import Listen as ListenAction

from .base import BaseTask
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result

DEFAULT_WAIT_S = 8.0  # how long to wait for someone to start speaking
UTTERANCE_MARGIN_S = 50.0  # speaking plus speech-to-text after the wait (bridge: 40 s)
NAME_PATTERN = r"(?:I am|I'm|my name is|call me)\s+(?:der |die )?(\w[\w\-]*)"


class Listen(BaseTask):
    """Records one utterance; the text is in .text afterwards."""

    def __init__(
        self, priority: TaskPriority = TaskPriority.LOW, max_silent_before: float = DEFAULT_WAIT_S
    ):
        """Stores how long to wait for speech.

        Args:
            priority: What a failure means for the mission.
            max_silent_before: Seconds to wait for someone to start speaking.
        """
        super().__init__("Listen", priority)
        self.wait_s = max_silent_before
        self.text: str | None = None

    async def run(self, robot: Any, state: Any) -> bool:
        """Records speech with audio/listen.

        Args:
            robot: Georg with node and listen_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if something was understood.
        """
        result = await wait_for_action_result(
            robot.listen_client,
            listen_goal(self.wait_s),
            timeout=self.wait_s + UTTERANCE_MARGIN_S,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        self.text = (result.transcript if result is not None else "").strip()
        robot.node.get_logger().info(f"Listen: heard {self.text!r}")
        return bool(self.text)


def listen_goal(wait_s: float) -> ListenAction.Goal:
    """Builds the goal for audio/listen in speech mode.

    Args:
        wait_s: Seconds to wait for someone to start speaking.

    Returns:
        The goal.
    """
    return ListenAction.Goal(mode=ListenAction.Goal.MODE_SPEECH, timeout_sec=float(wait_s))


def extract_name(text: str | None) -> str | None:
    """Finds the name in an answer to "what's your name?".

    Args:
        text: Recognised answer.

    Returns:
        The capitalised name, or None if none is found.
    """
    if not text:
        return None
    answer = text.strip().strip(".!?, ")
    match = re.search(NAME_PATTERN, answer, flags=re.IGNORECASE)
    if match:
        return match.group(1).capitalize()
    words = answer.split()
    return words[0].capitalize() if len(words) == 1 else None
