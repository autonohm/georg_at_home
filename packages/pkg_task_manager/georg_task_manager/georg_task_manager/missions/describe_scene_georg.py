"""Mission describe_scene_georg: like describe_scene, with Georg's own household model.

- get_mission: the task list
"""

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.DescribeScene import DescribeScene
from georg_task_manager.tasks.detection import GEORG_MODEL_ID, StartDetection, StopDetection
from georg_task_manager.tasks.Speak import Speak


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
