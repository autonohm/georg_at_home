"""The missions the task manager can start, by string id.

- MISSIONS: id -> (display name, mission factory)
- build_mission: the task list of a mission, None for unknown ids
"""

from typing import Callable

from georg_task_manager.missions.DescribeScene import get_mission as describe_scene
from georg_task_manager.missions.DescribeSceneGeorg import get_mission as describe_scene_georg
from georg_task_manager.missions.FaceTracking import get_mission as face_tracking
from georg_task_manager.missions.Greeting import get_mission as greeting
from georg_task_manager.missions.GreetPerson import get_mission as greet_person
from georg_task_manager.missions.Nav2_Test import get_mission as nav2_test
from georg_task_manager.missions.PartyReception import get_mission as party_reception
from georg_task_manager.missions.safety_test import get_mission as safety_test
from georg_task_manager.missions.StartObjectFaceDetection import get_mission as vision_on
from georg_task_manager.missions.StartTaskManager import get_mission as start_task_manager
from georg_task_manager.missions.StopObjectFaceDetection import get_mission as vision_off

MISSIONS: dict[str, tuple[str, Callable[[], list]]] = {
    "start_task_manager": ("Start task manager", start_task_manager),
    "greeting": ("Greeting", greeting),
    "vision_on": ("Vision on", vision_on),
    "vision_off": ("Vision off", vision_off),
    "greet_person": ("Greet person", greet_person),
    "party_reception": ("Party reception", party_reception),
    "face_tracking": ("Face tracking", face_tracking),
    "nav2_test": ("Nav2 test", nav2_test),
    "describe_scene": ("Describe scene", describe_scene),
    "describe_scene_georg": ("Describe scene (own model)", describe_scene_georg),
    "safety_test": ("Safety test (sim only)", safety_test),
}


def build_mission(mission_id: str) -> list | None:
    """Builds the task list of a mission.

    Args:
        mission_id: Key of MISSIONS.

    Returns:
        A new task list, or None if the id is unknown.
    """
    entry = MISSIONS.get(mission_id)
    return entry[1]() if entry else None
