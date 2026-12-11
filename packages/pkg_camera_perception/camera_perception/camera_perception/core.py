"""Turns 3D detections of a camera detector into perception answers. Pure logic, no ROS.

- Seen: one detected object with its 3D box in the map frame
- usable: drops weak or implausibly large detections
- recent: the detections younger than an age limit, best first
- match: compares found objects with the true ones (evaluation)
"""

import math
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


@dataclass(frozen=True)
class Placed:
    """An object of a class at a position in the map frame [m] (for evaluation)."""

    class_id: str
    x: float
    y: float
    z: float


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


def match(truth: list[Placed], found: list[Placed], radius_m: float) -> dict:
    """Pairs found objects with true objects of the same class, nearest pairs first.

    Each true object is matched at most once; found objects without a partner count as
    false positives.

    Args:
        truth: The true objects.
        found: The objects the perception reported.
        radius_m: Largest distance of a match [m].

    Returns:
        Counts per class, recall (None without truth), mean position error and false positives.
    """
    pairs = sorted(
        (math.dist(_xyz(t), _xyz(f)), ti, fi)
        for ti, t in enumerate(truth)
        for fi, f in enumerate(found)
        if t.class_id == f.class_id and math.dist(_xyz(t), _xyz(f)) <= radius_m
    )
    used_truth, used_found, errors = set(), set(), []
    for distance, ti, fi in pairs:
        if ti not in used_truth and fi not in used_found:
            used_truth.add(ti)
            used_found.add(fi)
            errors.append(distance)
    classes = {}
    for index, obj in enumerate(truth):
        entry = classes.setdefault(obj.class_id, {"true": 0, "found": 0, "false_positives": 0})
        entry["true"] += 1
        entry["found"] += index in used_truth
    for index, obj in enumerate(found):
        entry = classes.setdefault(obj.class_id, {"true": 0, "found": 0, "false_positives": 0})
        entry["false_positives"] += index not in used_found
    return {
        "true_objects": len(truth),
        "found": len(used_truth),
        "recall": len(used_truth) / len(truth) if truth else None,
        "mean_error_m": sum(errors) / len(errors) if errors else None,
        "max_error_m": max(errors, default=None),
        "false_positives": len(found) - len(used_found),
        "classes": classes,
    }


def _xyz(obj: Placed) -> Vector:
    return (obj.x, obj.y, obj.z)
