"""The pib gestures the missions use, as ready Gesture tasks (all LOW priority).

- look_at, point_to, greet_person: gestures towards a point or person
- go_rest, open_hand, close_hand, offer_hand: arm and hand poses
"""

from .gesture import Gesture, GestureSpec

Point = tuple[float, float, float]  # camera frame, in mm


def look_at(target_mm: Point) -> Gesture:
    """Turns the head towards a point.

    Args:
        target_mm: Point in the camera frame, in mm.

    Returns:
        The task.
    """
    return Gesture(GestureSpec("look_at", target_mm=target_mm))


def point_to(target_mm: Point, side: str, mode: str, hand: str) -> Gesture:
    """Points at a point with one arm.

    Args:
        target_mm: Point in the camera frame, in mm.
        side: Arm, "left" or "right".
        mode: Arm pose, e.g. "bent_arm".
        hand: Hand pose, e.g. "open_hand".

    Returns:
        The task.
    """
    return Gesture(GestureSpec("point_to", target_mm, side, mode, hand))


def greet_person(side: str, mode: str = "none", target_mm: Point | None = None) -> Gesture:
    """Greets a person, e.g. by waving.

    Args:
        side: Arm, "left" or "right".
        mode: Greeting, e.g. "wave".
        target_mm: Where the person is, in the camera frame in mm; None = straight ahead.

    Returns:
        The task.
    """
    return Gesture(GestureSpec("greet_person", target_mm, side, mode))


def go_rest() -> Gesture:
    """Lowers both arms.

    Returns:
        The task.
    """
    return Gesture(GestureSpec("go_rest", mode="arms_down"))


def open_hand(side: str) -> Gesture:
    """Opens one hand.

    Args:
        side: Hand, "left" or "right".

    Returns:
        The task.
    """
    return Gesture(GestureSpec("open_hand", side=side))


def close_hand(side: str) -> Gesture:
    """Closes one hand.

    Args:
        side: Hand, "left" or "right".

    Returns:
        The task.
    """
    return Gesture(GestureSpec("close_hand", side=side))


def offer_hand(side: str) -> Gesture:
    """Holds one hand out flat, e.g. to take a bag.

    Args:
        side: Hand, "left" or "right".

    Returns:
        The task.
    """
    return Gesture(GestureSpec("offer_hand", side=side, mode="horizontal_hand"))
