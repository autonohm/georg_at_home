"""Choose the mission from MISSION_ID or, without it, on the terminal.

- MISSIONS: id -> (label, mission factory)
- select_mission: task list of the chosen mission, None for exit or invalid input
"""

import os

from georg_task_manager.missions.DescribeScene import get_mission as DescribeScene
from georg_task_manager.missions.DescribeSceneGeorg import get_mission as DescribeSceneGeorg
from georg_task_manager.missions.FaceTracking import get_mission as FaceTracking
from georg_task_manager.missions.Greeting import get_mission as Greeting
from georg_task_manager.missions.GreetPerson import get_mission as GreetPerson
from georg_task_manager.missions.Nav2_Test import get_mission as Nav2Test
from georg_task_manager.missions.PartyReception import get_mission as PartyReception
from georg_task_manager.missions.safety_test import get_mission as SafetyTest
from georg_task_manager.missions.StartObjectFaceDetection import (
    get_mission as StartObjectFaceDetection,
)
from georg_task_manager.missions.StartTaskManager import get_mission as StartTaskManager
from georg_task_manager.missions.StopObjectFaceDetection import (
    get_mission as StopObjectFaceDetection,
)

MISSIONS = {
    "1": ("StartTaskManager", StartTaskManager),
    "3": ("Greeting", Greeting),
    "4": ("Vision on", StartObjectFaceDetection),
    "5": ("Vision off", StopObjectFaceDetection),
    "6": ("Greet person V2", GreetPerson),
    "7": ("Party Reception", PartyReception),
    "8": ("Face Tracking", FaceTracking),
    "9": ("Nav2 Test", Nav2Test),
    "10": ("Describe Scene", DescribeScene),
    "11": ("Describe Scene (own model)", DescribeSceneGeorg),
    "12": ("Safety Test (sim only)", SafetyTest),
}


def select_mission() -> list | None:
    """Return the task list of the mission chosen by MISSION_ID or on the terminal.

    Returns:
        The tasks, or None for "0" (exit) and unknown ids.
    """
    mission_id = os.environ.get("MISSION_ID")
    if mission_id is None:
        print("\n==================================\n         TASK MANAGER")
        print("==================================")
        for key, (label, _) in MISSIONS.items():
            print(f"{key} - {label}")
        print("0 - Exit")
        mission_id = input("\nSelect Mission: ")
    if mission_id not in MISSIONS:
        if mission_id != "0":
            print("\nInvalid selection.\n")
        return None
    return MISSIONS[mission_id][1]()
