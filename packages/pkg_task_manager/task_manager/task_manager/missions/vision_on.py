"""Mission vision_on: starts object and face detection on pib's camera.

- get_mission: the task list
"""

from task_manager.tasks.base import BaseTask
from task_manager.tasks.detection import (
    COCO_MODEL_ID,
    FACE_MODEL_ID,
    FACE_SHAVES,
    StartDetection,
)
from task_manager.tasks.priority import HIGH


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    return [
        StartDetection(COCO_MODEL_ID, HIGH),
        StartDetection(FACE_MODEL_ID, HIGH, FACE_SHAVES),
    ]
