"""Turns 3D detections of a camera detector into perception answers. Pure logic, no ROS.

- Seen: one detected object with its 3D box in the map frame
- usable: drops weak or implausibly large detections
- recent: the detections younger than an age limit, best first
"""

from dataclasses import dataclass

Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Seen:
    """One detection.

    Attributes:
        class_id: Object class of the detector, e.g. "cup".
        score: Detector confidence 0..1.
        position: Box centre in the map frame [m].
        size: Box edges along x, y, z [m].
        stamp_s: Time of the camera image [s].
    """

    class_id: str
    score: float
    position: Vector
    size: Vector
    stamp_s: float


def usable(seen: Seen, min_score: float, max_size_m: float) -> bool:
    """Tells whether a detection is good enough to report.

    A box larger than any household object means the depth inside the image box hit the
    background, so its position is wrong.

    Args:
        seen: The detection.
        min_score: Lowest accepted confidence 0..1.
        max_size_m: Largest accepted box edge [m].

    Returns:
        True if the detection is confident and has a plausible size.
    """
    return seen.score >= min_score and max(seen.size) <= max_size_m


def recent(seen: list[Seen], now_s: float, max_age_s: float, class_ids: list[str]) -> list[Seen]:
    """Selects the detections that are still current.

    Args:
        seen: Detections, any age.
        now_s: Current time [s].
        max_age_s: Oldest accepted detection age [s].
        class_ids: Classes to keep; empty = all.

    Returns:
        The current detections of the classes, highest score first.
    """
    keep = [
        s
        for s in seen
        if now_s - s.stamp_s <= max_age_s and (not class_ids or s.class_id in class_ids)
    ]
    return sorted(keep, key=lambda s: s.score, reverse=True)
