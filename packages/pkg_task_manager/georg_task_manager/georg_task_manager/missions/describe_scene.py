"""Mission describe_scene: Georg says what pib's COCO model sees (the model must run).

- get_mission: the task list
"""

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.describe_scene import DescribeScene
from georg_task_manager.tasks.speak import Speak


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    return [
        DescribeScene(),
        Speak(lambda state: state.scene_description),
    ]
