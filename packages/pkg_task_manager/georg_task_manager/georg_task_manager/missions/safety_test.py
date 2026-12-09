"""Sim-only mission for the P3 safety gate: drive across the Arena.

The goal is given in Arena world coordinates; in the simulation the map frame equals the
world frame because odometry starts at the world's start pose. On the robot the same goal
would be relative to where Georg was started, so do not run it there.

- get_mission: wait for the map pose, then drive to the desk (Schreibtisch)
"""

from georg_task_manager.tasks.NavigatePose import NavigatePose
from georg_task_manager.tasks.ReturnToIdle import ReturnToIdle
from georg_task_manager.tasks.wait_for_pose import WaitForPose

DESK_X_M, DESK_Y_M, DESK_YAW_DEG = 7.05, 7.6, 15.0  # Arena.yaml place "Schreibtisch"


def get_mission() -> list:
    """Build the safety test mission.

    Returns:
        Task list for the task manager.
    """
    return [
        WaitForPose(),
        NavigatePose(DESK_X_M, DESK_Y_M, DESK_YAW_DEG, timeout_s=120.0),
        ReturnToIdle(),
    ]
