"""Mission party_reception: fetches a guest at the door and brings them to the host.

Poses are in the map frame of the robot's own run (origin = where Georg was started).

- get_mission: the task list
"""

from georg_task_manager.missions.reception import AHEAD_MM, arms_ready, introduce_and_ask, take_item
from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.gestures import go_rest, look_at, offer_hand, open_hand, point_to
from georg_task_manager.tasks.navigate_pose import NavigatePose
from georg_task_manager.tasks.speak import Speak
from georg_task_manager.tasks.wait import Wait
from georg_task_manager.tasks.wait_for_pose import WaitForPose

START = (0.0, 0.0, 0.0)  # x, y in m, yaw in degrees
DOOR = (2.9, 1.35, -90.0)
LIVING_ROOM = (0.77, -0.24, -30.0)
SIDE_DESK = (1.16, 0.44, -30.0)
DRIVE_TIMEOUT_S = 60.0
HOST_MM = (1000.0, -800.0, -200.0)  # camera frame
SEAT_MM = (1000.0, -500.0, -200.0)


def get_mission() -> list[BaseTask]:
    """Builds the mission.

    Returns:
        Task list for the task manager.
    """
    guest: dict = {}
    return [
        WaitForPose(),
        Speak("STARTING MISSION PartyReception driving to start position"),
        *arms_ready(),
        NavigatePose(START, DRIVE_TIMEOUT_S),
        Wait(5.0),
        Speak(
            "Guest should be arriving right about now I m gonna take a look "
            "if they are already at the entrance."
        ),
        NavigatePose(DOOR, DRIVE_TIMEOUT_S),
        *introduce_and_ask(guest),
        *take_item(guest, "welcoming gift"),
        *_introduce_to_host(guest),
        *_hand_over_gift(),
    ]


def _introduce_to_host(guest: dict) -> list[BaseTask]:
    return [
        Speak(lambda _s: f"{guest['name']}, please follow me to the living room."),
        NavigatePose(LIVING_ROOM, DRIVE_TIMEOUT_S),
        Wait(3.0),
        Speak(
            lambda _s: (
                f"May I introduce {guest['name']}, his favorite drink is "
                f"{guest['drink']} also he got a welcoming gift for you"
            )
        ),
        Speak(lambda _s: f"{guest['name']}, I have a free seat for you"),
        look_at(HOST_MM),
        point_to(SEAT_MM, "right", "bent_arm", "open_hand"),
        Speak("Please take the seat to my right"),
        Wait(2.0),
        look_at(AHEAD_MM),
        go_rest(),
    ]


def _hand_over_gift() -> list[BaseTask]:
    return [
        Speak("I am going to bring your welcoming gift to the host now"),
        NavigatePose(SIDE_DESK, DRIVE_TIMEOUT_S),
        Speak("Here is your welcoming gift, please take it"),
        offer_hand("left"),
        open_hand("left"),
        Wait(3.0),
        go_rest(),
        Speak(
            "I am going to drive back to wait for the next guest now, "
            "please enjoy your time together"
        ),
        NavigatePose(START, DRIVE_TIMEOUT_S),
    ]
