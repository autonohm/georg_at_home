"""Building blocks of the reception missions: greet a guest and take something from them.

- AHEAD_MM: a point straight ahead at head height
- arms_ready: head straight, arms down, hands open
- introduce_and_ask: Georg introduces himself, waves and asks name and drink
- take_item: asks whether the guest brought something and holds the hand out for it
"""

from typing import Any

from georg_task_manager.missions.dialog import ask, heard_yes
from georg_task_manager.tasks.base import BaseTask
from georg_task_manager.tasks.branch import If
from georg_task_manager.tasks.gestures import (
    close_hand,
    go_rest,
    greet_person,
    look_at,
    offer_hand,
    open_hand,
)
from georg_task_manager.tasks.listen import extract_name
from georg_task_manager.tasks.speak import Speak
from georg_task_manager.tasks.wait import Wait

AHEAD_MM = (1000.0, 0.0, 200.0)  # camera frame
HAND_OVER_S = 5.0  # time to put something into the open hand


def arms_ready() -> list[BaseTask]:
    """Head straight, arms down, both hands open.

    Returns:
        The tasks.
    """
    return [look_at(AHEAD_MM), go_rest(), open_hand("left"), open_hand("right")]


def introduce_and_ask(guest: dict[str, Any]) -> list[BaseTask]:
    """Georg introduces himself, waves and asks for name and favourite drink.

    Args:
        guest: Gets "name" and "drink".

    Returns:
        The tasks.
    """
    return [
        Speak("Hi, my name is Georg."),
        greet_person("right", "wave", AHEAD_MM),
        go_rest(),
        *ask("What's your name?", guest, "name", extract_name),
        Speak(lambda _s: f"Nice to meet you {guest['name']}, you are welcome!"),
        *ask(lambda _s: f"{guest['name']}, what's your favorite drink?", guest, "drink"),
        Speak(lambda _s: f"All right, {guest['drink']} is a good choice"),
    ]


def take_item(guest: dict[str, Any], item: str) -> list[BaseTask]:
    """Asks whether the guest brought the item and takes it into the left hand.

    Args:
        guest: Gets "has_item".
        item: What to ask for, e.g. "bag".

    Returns:
        The tasks; ends with the arms down.
    """
    return [
        *ask(f"Do you have a {item} with you?", guest, "has_item"),
        If(
            lambda _s: heard_yes(guest["has_item"]),
            then=[
                offer_hand("left"),
                Speak(
                    f"Okay, I will take your {item}. Please put it in my hand "
                    f"and I will close my hand after {HAND_OVER_S:.0f} seconds."
                ),
                Wait(HAND_OVER_S),
                close_hand("left"),
                Wait(2.0),
            ],
            otherwise=[Speak("Okay.")],
        ),
        go_rest(),
    ]
