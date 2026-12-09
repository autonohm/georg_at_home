"""Mission face_tracking: receives a guest at the door without driving (qualification run).

Starts object and face detection, greets the guest, takes their bag and shows them the
living room to the right.

- get_mission: the task list
"""

from georg_task_manager.missions.reception import AHEAD_MM, arms_ready, introduce_and_ask, take_item
from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.detection import (
    COCO_MODEL_ID,
    FACE_MODEL_ID,
    FACE_SHAVES,
    StartDetection,
    StopDetection,
)
from georg_task_manager.tasks.gestures import go_rest, look_at, point_to
from georg_task_manager.tasks.priority import HIGH, MID
from georg_task_manager.tasks.Speak import Speak

LIVING_ROOM_MM = (1000.0, -500.0, -200.0)  # to Georg's right, camera frame


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    guest: dict = {}
    return [
        StartDetection(COCO_MODEL_ID, HIGH),
        StartDetection(FACE_MODEL_ID, MID, FACE_SHAVES),
        *arms_ready(),
        *introduce_and_ask(guest),
        *take_item(guest, "bag"),
        point_to(LIVING_ROOM_MM, "right", "bent_arm", "open_hand"),
        Speak(lambda _s: f"{guest['name']}, please come in. To my right is the living room."),
        look_at(AHEAD_MM),
        go_rest(),
        Speak("Please take a free seat and make your self at home."),
        StopDetection(FACE_MODEL_ID, MID),
        StopDetection(COCO_MODEL_ID, HIGH),
    ]
