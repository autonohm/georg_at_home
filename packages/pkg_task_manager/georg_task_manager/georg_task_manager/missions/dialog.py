"""Building blocks for questions in missions.

- ask: says a question, listens and stores the parsed answer
- heard_yes: tells whether an answer contains "yes"
"""

import re
from typing import Any, Callable

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.Listen import Listen
from georg_task_manager.tasks.Remember import Remember
from georg_task_manager.tasks.Speak import Speak, Text


def ask(
    question: Text,
    answers: dict[str, Any],
    key: str,
    parse: Callable[[str], Any] = str.strip,
) -> list[BaseTask]:
    """Builds the tasks for one question.

    Args:
        question: Text to say, or a function of the mission state.
        answers: Where the answer is stored while the mission runs.
        key: Key of the answer in answers.
        parse: Turns the heard text into the stored value, e.g. extract_name.

    Returns:
        Speak, Listen and Remember; nothing understood stores "".
    """
    listen = Listen()

    def store(_state: Any) -> None:
        answers[key] = parse(listen.text or "") or ""

    return [Speak(question), listen, Remember(store)]


def heard_yes(text: str | None) -> bool:
    """Tells whether an answer contains the word "yes".

    Args:
        text: Recognised answer.

    Returns:
        True for "Yes!", "yes, I do"; False for "yesterday" or nothing.
    """
    return "yes" in re.findall(r"[a-z]+", (text or "").lower())
