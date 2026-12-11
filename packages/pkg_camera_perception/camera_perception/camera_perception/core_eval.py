"""Evaluates a perception run against the true objects of a world. Pure logic, no ROS.

- Placed: an object of a class at a position
- objects_near: the true objects of some classes near a path
- match: pairs found and true objects, recall and position errors
- marked_costmap, png: costmap picture with true and found objects
"""

import math
import struct
import zlib
from dataclasses import dataclass

import numpy as np

Vector = tuple[float, float, float]
RGB = tuple[int, int, int]
UNKNOWN_GREY = 160
MARK_HALF_PX = 2


@dataclass(frozen=True)
class Placed:
    """An object of a class at a position in the map frame [m] (for evaluation)."""

    class_id: str
    x: float
    y: float
    z: float


def match(truth: list[Placed], found: list[Placed], radius_m: float) -> dict:
    """Pairs found objects with true objects of the same class, nearest pairs first.

    Each true object is matched at most once; found objects without a partner count as
    false positives.

    Args:
        truth: The true objects.
        found: The objects the perception reported.
        radius_m: Largest distance of a match [m].

    Returns:
        Counts per class, recall (None without truth), mean position error, false positives and
        the matched pairs as indices into truth and found.
    """
    matches = _nearest_pairs(truth, found, radius_m)
    errors = [m["error_m"] for m in matches]
    return {
        "true_objects": len(truth),
        "found": len(matches),
        "recall": len(matches) / len(truth) if truth else None,
        "mean_error_m": sum(errors) / len(errors) if errors else None,
        "max_error_m": max(errors, default=None),
        "false_positives": len(found) - len(matches),
        "classes": _per_class(truth, found, matches),
        "matches": matches,
    }


def objects_near(
    scene: dict, classes: dict[str, str], points: list[tuple], radius_m: float
) -> dict:
    """Selects the scene objects of some categories near any of some points.

    Args:
        scene: Objects by name, each with ``category`` and ``position`` [x, y, z] in metres.
        classes: Category -> class name to report; other categories are skipped.
        points: Points whose x, y [m] come first.
        radius_m: Largest horizontal distance to a point [m].

    Returns:
        Placed objects with the mapped class, by object name.
    """
    near = {}
    for name, obj in scene.items():
        x, y, z = obj["position"]
        if obj["category"] in classes and any(math.dist((x, y), p[:2]) <= radius_m for p in points):
            near[name] = Placed(classes[obj["category"]], x, y, z)
    return near


def marked_costmap(
    cost: np.ndarray, origin_xy: tuple[float, float], resolution_m: float, marks: list
) -> np.ndarray:
    """Turns a costmap into an RGB picture with coloured object marks, north up.

    Args:
        cost: Cells, row 0 at the map origin, values -1 (unknown) or 0..100.
        origin_xy: Map position of cell (0, 0) [m].
        resolution_m: Cell size [m].
        marks: Pairs of (list of Placed, RGB colour); later pairs paint over earlier ones.

    Returns:
        Image rows top to bottom, uint8 RGB.
    """
    grey = np.where(cost < 0, UNKNOWN_GREY, 255 - cost.astype(np.int32) * 255 // 100)
    rgb = np.repeat(grey.astype(np.uint8)[:, :, None], 3, axis=2)
    for objects, colour in marks:
        for obj in objects:
            col = int((obj.x - origin_xy[0]) / resolution_m)
            row = int((obj.y - origin_xy[1]) / resolution_m)
            rows = slice(max(row - MARK_HALF_PX, 0), row + MARK_HALF_PX + 1)
            rgb[rows, max(col - MARK_HALF_PX, 0) : col + MARK_HALF_PX + 1] = colour
    return np.flipud(rgb)


def png(rgb: np.ndarray) -> bytes:
    """Encodes an RGB image as PNG without an image library.

    Args:
        rgb: Image rows top to bottom, uint8, shape (height, width, 3).

    Returns:
        The PNG file content.
    """
    raw = b"".join(b"\x00" + row.tobytes() for row in rgb)
    header = struct.pack(">IIBBBBB", rgb.shape[1], rgb.shape[0], 8, 2, 0, 0, 0)
    chunks = [(b"IHDR", header), (b"IDAT", zlib.compress(raw)), (b"IEND", b"")]
    return b"\x89PNG\r\n\x1a\n" + b"".join(
        struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)) for t, d in chunks
    )


def _nearest_pairs(truth: list[Placed], found: list[Placed], radius_m: float) -> list[dict]:
    pairs = sorted(
        (math.dist(_xyz(t), _xyz(f)), ti, fi)
        for ti, t in enumerate(truth)
        for fi, f in enumerate(found)
        if t.class_id == f.class_id and math.dist(_xyz(t), _xyz(f)) <= radius_m
    )
    used_truth, used_found, matches = set(), set(), []
    for distance, ti, fi in pairs:
        if ti not in used_truth and fi not in used_found:
            used_truth.add(ti)
            used_found.add(fi)
            matches.append({"truth": ti, "found": fi, "error_m": distance})
    return matches


def _per_class(truth: list[Placed], found: list[Placed], matches: list[dict]) -> dict:
    matched_truth = {m["truth"] for m in matches}
    matched_found = {m["found"] for m in matches}
    classes = {obj.class_id: {"true": 0, "found": 0, "false_positives": 0} for obj in truth + found}
    for index, obj in enumerate(truth):
        classes[obj.class_id]["true"] += 1
        classes[obj.class_id]["found"] += index in matched_truth
    for index, obj in enumerate(found):
        classes[obj.class_id]["false_positives"] += index not in matched_found
    return classes


def _xyz(obj: Placed) -> Vector:
    return (obj.x, obj.y, obj.z)
