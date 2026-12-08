"""Chooses the hand for a grasp from the object position. Pure logic, no ROS.

- Hand: left or right hand
- GraspChoice: chosen hand and distance to the object
- choose_hand: picks the hand if the object is within reach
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
        x: Object position forward in metres (robot frame).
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
