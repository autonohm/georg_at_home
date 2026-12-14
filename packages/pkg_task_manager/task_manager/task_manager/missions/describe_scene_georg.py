"""Mission describe_scene_georg: like describe_scene, with Georg's own household model.

- get_mission: the task list
"""

from task_manager.tasks.base import BaseTask
from task_manager.tasks.describe_scene import DescribeScene
from task_manager.tasks.detection import GEORG_MODEL_ID, StartDetection, StopDetection
from task_manager.tasks.speak import Speak


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    return [
        StartDetection(GEORG_MODEL_ID),
        DescribeScene(GEORG_MODEL_ID),
        Speak(lambda state: state.scene_description),
        StopDetection(GEORG_MODEL_ID),
    ]
