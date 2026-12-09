"""The missions the task manager can start, by string id.

- MISSIONS: id -> (display name, mission factory)
- build_mission: the task list of a mission, None for unknown ids
"""

from typing import Callable

from georg_task_manager.missions.describe_scene import get_mission as describe_scene
from georg_task_manager.missions.describe_scene_georg import get_mission as describe_scene_georg
from georg_task_manager.missions.face_tracking import get_mission as face_tracking
from georg_task_manager.missions.greet_person import get_mission as greet_person
from georg_task_manager.missions.greeting import get_mission as greeting
from georg_task_manager.missions.nav2_test import get_mission as nav2_test
from georg_task_manager.missions.party_reception import get_mission as party_reception
from georg_task_manager.missions.priority_test import get_mission as priority_test
from georg_task_manager.missions.safety_test import get_mission as safety_test
from georg_task_manager.missions.start_task_manager import get_mission as start_task_manager
from georg_task_manager.missions.vision_off import get_mission as vision_off
from georg_task_manager.missions.vision_on import get_mission as vision_on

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
    "priority_test": ("Priority test (sim only)", priority_test),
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
