"""Object memory: merges detections in the map frame into one entry per real object.

- Observation: one detected object at one time
- Remembered: one object of the memory with its averaged position
- merge: adds observations to the memory, same class within a radius = same object
- select: the remembered objects of some classes
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass

#Question: merkt er sich auch größe farbe und etc. weil das wäre auch nicht unwichtig ? Und wie gut passt das zu RAI ?
@dataclass(frozen=True)
class Observation:
    """One detection.

    Attributes:
        class_id: Object class, e.g. "bottle".
        x: Position along x of the map frame [m].
        y: Position along y of the map frame [m].
        z: Height above the floor [m].
        stamp_s: Time of the detection [s].
    """

    class_id: str
    x: float
    y: float
    z: float
    stamp_s: float


@dataclass
class Remembered:
    """One object of the memory.

    Attributes:
        class_id: Object class.
        x: Mean position along x of the map frame [m].
        y: Mean position along y of the map frame [m].
        z: Mean height [m].
        last_seen_s: Time of the latest detection [s].
        count: Number of detections merged into it.
    """

    class_id: str
    x: float
    y: float
    z: float
    last_seen_s: float
    count: int = 1


def merge(memory: list[Remembered], seen: Iterable[Observation], radius_m: float) -> None:
    """Adds observations to the memory in place.

    An observation of the same class within radius_m of a remembered object updates its mean
    position; otherwise it becomes a new object.

    Args:
        memory: Remembered objects, changed in place.
        seen: New observations.
        radius_m: Largest distance between two detections of the same object [m].
    """
    for obs in seen:
        near = [
            item
            for item in memory
            if item.class_id == obs.class_id
            and math.dist((item.x, item.y), (obs.x, obs.y)) <= radius_m
        ]
        if not near:
            memory.append(Remembered(obs.class_id, obs.x, obs.y, obs.z, obs.stamp_s))
            continue
        item = min(near, key=lambda m: math.dist((m.x, m.y), (obs.x, obs.y)))
        item.count += 1
        item.x += (obs.x - item.x) / item.count
        item.y += (obs.y - item.y) / item.count
        item.z += (obs.z - item.z) / item.count
        item.last_seen_s = max(item.last_seen_s, obs.stamp_s)


def select(memory: list[Remembered], class_ids: Iterable[str]) -> list[Remembered]:
    """Picks remembered objects by class.

    Args:
        memory: Remembered objects.
        class_ids: Classes to keep; empty = all.

    Returns:
        The matching objects, most recently seen first.
    """
    wanted = set(class_ids)
    found = [item for item in memory if not wanted or item.class_id in wanted]
    return sorted(found, key=lambda item: item.last_seen_s, reverse=True)
