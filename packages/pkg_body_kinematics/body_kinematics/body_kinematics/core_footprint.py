"""Footprint of the robot from its base and the current arm pose. Pure logic, no ROS.

- footprint: rectangle around the base and every arm point, plus a margin for the shells
- descendants: frames below a root frame in a TF tree
"""

from collections.abc import Iterable, Sequence

Point = tuple[float, float]


def footprint(points: Iterable[Point], body: Sequence[float], margin_m: float) -> list[Point]:
    """Axis-aligned rectangle around the base and the arm points.

    Args:
        points: x, y of arm frames in the base frame, metres.
        body: Base rectangle x_min, x_max, y_min, y_max in metres.
        margin_m: Added around each arm point for the shells around the frame origins, metres.
    Returns:
        Corners counter-clockwise, starting front left.
    """
    x0, x1, y0, y1 = body
    for x, y in points:
        x0, x1 = min(x0, x - margin_m), max(x1, x + margin_m)
        y0, y1 = min(y0, y - margin_m), max(y1, y + margin_m)
    return [(x1, y1), (x0, y1), (x0, y0), (x1, y0)]


def descendants(parents: dict[str, str], root: str) -> list[str]:
    """Frames whose chain of parents reaches the root.

    Args:
        parents: Frame -> parent frame (TF tree).
        root: Frame to start from (not included).
    Returns:
        All frames below the root.
    """
    below = []
    for frame in parents:
        parent = parents.get(frame)
        while parent is not None and parent != root:
            parent = parents.get(parent)
        if parent == root:
            below.append(frame)
    return below
