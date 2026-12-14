"""Mission greeting: Georg introduces himself, asks name and favourite drink.

- get_mission: the task list
"""

from task_manager.missions.reception import introduce_and_ask
from task_manager.tasks.base import BaseTask
from task_manager.tasks.speak import Speak


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    guest: dict = {}
    return [
        *introduce_and_ask(guest),
        Speak(lambda _s: f"{guest['name']}, please follow me to the living room."),
    ]
