"""Mission vision_off: stops object and face detection on pib's camera.

- get_mission: the task list
"""

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.detection import COCO_MODEL_ID, FACE_MODEL_ID, StopDetection
from georg_task_manager.tasks.priority import HIGH


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    return [
        StopDetection(COCO_MODEL_ID, HIGH),
        StopDetection(FACE_MODEL_ID, HIGH),
    ]
