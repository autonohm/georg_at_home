"""Mission start_task_manager: Georg says that the task manager is ready.

- get_mission: the task list
"""

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.speak import Speak


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    return [
        Speak("STARTING TaskManager"),
    ]
