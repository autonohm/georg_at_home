"""Walls of an InteriorGS apartment from its structure.json, open where the doors are. No ROS.

The SAGE-3D floor plan mesh cannot be used for the walls: MuJoCo collides with the convex hull
of a mesh, and one wall loop as a hull would fill whole rooms.

- Box: centre, half size and yaw of one wall piece
- wall_boxes: the wall pieces of structure.json, with a gap and a lintel per door
"""

import math
from dataclasses import dataclass

DOOR = "DOOR"  # windows keep the wall closed: their sill is above the lidars


@dataclass(frozen=True)
class Box:
    """One wall piece in the map frame, metres and radians."""

    centre: tuple[float, float, float]
    half: tuple[float, float, float]  # along the wall, across it, up
    yaw: float


def wall_boxes(structure: dict) -> list[Box]:
    """Cut the walls of an apartment into boxes, leaving the doors open.

    Args:
        structure: Parsed structure.json with ``walls`` (location, thickness, height) and
            ``holes`` (type, profile of 3D corner points).
    Returns:
        Wall pieces, from wall to wall.
    """
    doors = [hole["profile"] for hole in structure.get("holes", []) if hole["type"] == DOOR]
    return [box for wall in structure["walls"] for box in _pieces(wall, doors)]


def _pieces(wall: dict, doors: list[list[list[float]]]) -> list[Box]:
    (x1, y1), (x2, y2) = wall["location"]
    length = math.hypot(x2 - x1, y2 - y1)
    if length < 1e-6:
        return []
    axis = ((x2 - x1) / length, (y2 - y1) / length)
    gaps = sorted(gap for gap in (_gap(wall, axis, length, door) for door in doors) if gap)
    height, spans, start = wall["height"], [], 0.0
    for begin, end, top in gaps:
        spans += [(start, begin, 0.0, height), (begin, end, top, height)]
        start = max(start, end)
    spans.append((start, length, 0.0, height))
    return [_box(wall, axis, span) for span in spans if span[1] > span[0] and span[3] > span[2]]


def _gap(
    wall: dict, axis: tuple[float, float], length: float, profile: list[list[float]]
) -> tuple[float, float, float] | None:
    (x1, y1), _ = wall["location"]
    along = [(x - x1) * axis[0] + (y - y1) * axis[1] for x, y, _ in profile]
    across = [abs((y - y1) * axis[0] - (x - x1) * axis[1]) for x, y, _ in profile]
    if max(across) > wall["thickness"]:
        return None  # the door is in another wall
    begin, end = max(0.0, min(along)), min(length, max(along))
    return (begin, end, max(z for *_, z in profile)) if end > begin else None


def _box(wall: dict, axis: tuple[float, float], span: tuple[float, float, float, float]) -> Box:
    begin, end, bottom, top = span
    (x1, y1), _ = wall["location"]
    middle = (begin + end) / 2
    return Box(
        (x1 + axis[0] * middle, y1 + axis[1] * middle, (bottom + top) / 2),
        ((end - begin) / 2, wall["thickness"] / 2, (top - bottom) / 2),
        math.atan2(axis[1], axis[0]),
    )
