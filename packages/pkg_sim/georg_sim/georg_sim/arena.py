"""Place y-up furniture prefabs on the footprints of a floor plan. Pure logic, no MuJoCo, no ROS.

Prefabs follow the THOR convention: y is up and the front faces local +z. In the map z is up
and a piece "faces" the map direction its front points to (0° = +x, 90° = +y).

- furniture_boxes: one box per piece of furniture from its footprint polygons
- placement: quarter turn and scale so a prefab fills a box
- rotation, quaternion, position: pose of the placed prefab
- frame_walls: walls around a rectangular floor
"""

import math
import re
from dataclasses import dataclass

import numpy as np

from georg_sim.world import Point

Box = tuple[Point, Point]  # (min x, min y), (max x, max y) in metres


@dataclass(frozen=True)
class Placement:
    """How a prefab is turned and scaled.

    Attributes:
        faces_deg: Map direction of the front in degrees, a multiple of 90.
        scale: Factors along the prefab's own x (width), y (height) and z (depth).
    """

    faces_deg: int
    scale: tuple[float, float, float]


def furniture_boxes(polygons: list[dict]) -> dict[str, Box]:
    """Group obstacle polygons into pieces of furniture (``Sofa``, ``Sofa#1`` … are one).

    Args:
        polygons: Polygons of a world YAML with ``name``, ``type`` and ``points``.
    Returns:
        Piece name -> axis-aligned box around all its parts.
    """
    points: dict[str, list] = {}
    for polygon in polygons:
        if polygon["type"] == "obstacle":
            name = re.sub(r"#\d+$", "", polygon["name"])
            points.setdefault(name, []).extend(polygon["points"])
    return {
        name: (tuple(np.min(pts, axis=0).tolist()), tuple(np.max(pts, axis=0).tolist()))
        for name, pts in points.items()
    }


def placement(box: Box, size: tuple, faces_deg: int, height: float | None = None) -> Placement:
    """Turn and scale a prefab so that its footprint fills the box.

    Args:
        box: Footprint the piece must fill, in metres.
        size: Prefab extent along its own x (width), y (height) and z (depth) in metres.
        faces_deg: Map direction the front should face in degrees (0, 90, 180 or 270).
        height: Height in metres; None scales the height like the footprint.
    Returns:
        The placement.
    Raises:
        ValueError: If the facing is not a quarter turn.
    """
    if faces_deg % 90:
        raise ValueError(f"furniture can only face along the axes, not {faces_deg}°")
    along_x = box[1][0] - box[0][0]
    along_y = box[1][1] - box[0][1]
    if faces_deg % 180 == 0:  # front along x: the depth lies on x
        along_x, along_y = along_y, along_x
    sx, sz = along_x / size[0], along_y / size[2]
    sy = height / size[1] if height else math.sqrt(sx * sz)
    return Placement(faces_deg % 360, (sx, sy, sz))


def rotation(faces_deg: int) -> np.ndarray:
    """Rotation from prefab to map: y up becomes z up, the front (+z) turns to the facing.

    Args:
        faces_deg: Map direction of the front in degrees.
    Returns:
        3x3 rotation matrix.
    """
    f = math.radians(faces_deg)
    return np.array(
        [[-math.sin(f), 0.0, math.cos(f)], [math.cos(f), 0.0, math.sin(f)], [0.0, 1.0, 0.0]]
    )


def quaternion(faces_deg: int) -> tuple[float, float, float, float]:
    """The rotation of ``rotation`` as a MuJoCo quaternion (w, x, y, z).

    Args:
        faces_deg: Map direction of the front in degrees.
    Returns:
        Unit quaternion: turn about z by facing + 90° after +90° about x.
    """
    half = math.radians(faces_deg + 90) / 2
    c, s, r = math.cos(half), math.sin(half), math.sqrt(0.5)
    return (c * r, c * r, s * r, s * r)


def position(box: Box, lo: np.ndarray, hi: np.ndarray, faces_deg: int, base_z: float) -> np.ndarray:
    """Origin of a turned prefab that centres it on the box and stands it on the base.

    Args:
        box: Footprint in metres.
        lo: Lower corner of the scaled prefab in its own frame, metres.
        hi: Upper corner of the scaled prefab in its own frame, metres.
        faces_deg: Map direction of the front in degrees.
        base_z: Height of the surface it stands on in metres (0 = floor).
    Returns:
        Map position of the prefab origin in metres.
    """
    corners = np.array(
        [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    )
    turned = corners @ rotation(faces_deg).T
    centre = (np.array(box[0]) + np.array(box[1])) / 2
    middle = (turned[:, :2].min(0) + turned[:, :2].max(0)) / 2
    return np.array([*(centre - middle), base_z - turned[:, 2].min()])


def frame_walls(floor: Box, thickness: float) -> list[tuple[Point, Point]]:
    """Four walls around a rectangular floor, inner faces on its edges, overlapping at corners.

    Args:
        floor: Floor rectangle in metres.
        thickness: Wall thickness in metres.
    Returns:
        (centre, half size) in x and y of each wall, metres.
    """
    lo, hi = np.array(floor[0]), np.array(floor[1])
    mid, half, t = (lo + hi) / 2, (hi - lo) / 2 + thickness, thickness / 2
    return [
        ((lo[0] - t, mid[1]), (t, half[1])),
        ((hi[0] + t, mid[1]), (t, half[1])),
        ((mid[0], lo[1] - t), (half[0], t)),
        ((mid[0], hi[1] + t), (half[0], t)),
    ]
