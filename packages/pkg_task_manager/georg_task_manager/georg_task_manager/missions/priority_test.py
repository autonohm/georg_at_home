"""Sim-only mission for the P5 gate: the priority rules with a goal Nav2 cannot reach.

A LOW drive that fails is dropped and the mission goes on; a CRITICAL one is retried and then
fails the mission, so the last sentence is never said.

- get_mission: the task list
"""

from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.navigate_pose import NavigatePose
from georg_task_manager.tasks.priority import CRITICAL
from georg_task_manager.tasks.speak import Speak
from georg_task_manager.tasks.wait_for_pose import WaitForPose

UNREACHABLE = (50.0, 50.0, 0.0)  # far outside the Arena (map frame = world frame in the sim)
DRIVE_TIMEOUT_S = 30.0
GO_ON = "The low priority goal failed, I go on."
NEVER = "This must never be said."


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    return [
        WaitForPose(),
        NavigatePose(UNREACHABLE, DRIVE_TIMEOUT_S),
        Speak(GO_ON),
        NavigatePose(UNREACHABLE, DRIVE_TIMEOUT_S, priority=CRITICAL),
        Speak(NEVER),
    ]
