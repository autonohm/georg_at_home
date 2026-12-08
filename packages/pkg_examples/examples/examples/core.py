"""Pure logic of the examples, no ROS: hand choice (topic example) and countdown (action example).

- Hand, GraspChoice: result types of the hand choice
- choose_hand: picks the hand if the object is within reach
- is_valid_start: checks a countdown goal before it is accepted
- countdown: the values the countdown reports, one per step
"""

import math
from dataclasses import dataclass
from enum import Enum


class Hand(Enum):
    """Hand used for the grasp."""

    LEFT = "left"
    RIGHT = "right"


@dataclass(frozen=True)
class GraspChoice:
    """Result of the hand choice.

    Attributes:
        hand: Chosen hand.
        distance_m: Distance to the object in metres.
    """

    hand: Hand
    distance_m: float


def choose_hand(x: float, y: float, z: float, max_reach_m: float) -> GraspChoice | None:
    """Chooses the hand for an object if it is within reach.

    Args:
        x: Object position forward in metres (robot frame, REP 103).
        y: Object position to the left in metres; positive means left.
        z: Object position upward in metres.
        max_reach_m: Maximum reach of the arm in metres.

    Returns:
        The chosen hand with distance, or None if the object is out of reach.
    """
    distance_m = math.dist((0.0, 0.0, 0.0), (x, y, z))
    if distance_m > max_reach_m:
        return None
    hand = Hand.LEFT if y > 0 else Hand.RIGHT
    return GraspChoice(hand=hand, distance_m=distance_m)


def is_valid_start(start: int, max_start: int) -> bool:
    """Checks whether a countdown may start at this value.

    Args:
        start: Requested first value of the countdown.
        max_start: Largest allowed first value.

    Returns:
        True if 1 <= start <= max_start.
    """
    return 1 <= start <= max_start


def countdown(start: int) -> list[int]:
    """Lists the values the countdown reports, one per step.

    Args:
        start: First value of the countdown.

    Returns:
        The values from start down to 1; empty if start is below 1.
    """
    return list(range(start, 0, -1))
