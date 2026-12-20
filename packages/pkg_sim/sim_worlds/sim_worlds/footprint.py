"""Floor-plan geometry of 3D scenes: footprints of geoms, hulls, areas, centroids.

No MuJoCo and nothing about Georg in here: geometry comes in as vertex arrays.

- convex_hull: 2D hull of points (monotone chain)
- footprints: floor-plan polygons of the geoms that reach into a height band, without the
  ones inside a bigger polygon (things on a table)
- bounds: axis-aligned box of several vertex arrays
- centroid: area centroid of a polygon
- nearest_parts: a polygon cut into the parts nearest to given centres
"""

from collections.abc import Sequence

import numpy as np

from sim_worlds.world import Point


def convex_hull(points: Sequence[Point]) -> list[Point]:
    """Compute the 2D convex hull (Andrew's monotone chain).

    Args:
        points: Points in metres.
    Returns:
        Hull corners counter-clockwise, starting at the lowest x.
    """
    pts = sorted(set((float(x), float(y)) for x, y in points))
    if len(pts) < 3:
        return pts

    return _half_hull(pts) + _half_hull(pts[::-1])


def footprints(
    vertex_sets: Sequence[np.ndarray], band: tuple[float, float], min_area_m2: float
) -> list[list[Point]]:
    """Project the geoms that reach into a height band onto the floor.

    Args:
        vertex_sets: One (N, 3) array of world vertices in metres per convex collision geom.
        band: Lowest and highest z in metres that the lidar and the base can touch.
        min_area_m2: Smaller footprints are dropped.
    Returns:
        Convex footprint polygons in metres, largest first.
    """
    polygons = []
    for vertices in vertex_sets:
        z = vertices[:, 2]
        if z.max() < band[0] or z.min() > band[1]:
            continue
        hull = convex_hull(vertices[:, :2].tolist())
        if len(hull) >= 3 and _area(hull) >= min_area_m2:
            polygons.append(hull)
    polygons.sort(key=_area, reverse=True)
    kept: list[list[Point]] = []
    for polygon in polygons:
        if not any(_covers(bigger, polygon) for bigger in kept):
            kept.append(polygon)
    return kept


def bounds(vertex_sets: Sequence[np.ndarray]) -> tuple[tuple, tuple]:
    """Axis-aligned box around several vertex arrays.

    Args:
        vertex_sets: (N, 3) arrays of world vertices in metres.
    Returns:
        Centre and size in metres.
    """
    allv = np.vstack(vertex_sets)
    lo, hi = allv.min(axis=0), allv.max(axis=0)
    return tuple(((lo + hi) / 2).tolist()), tuple((hi - lo).tolist())


def centroid(polygon: list[Point]) -> Point:
    """Area centroid of a simple polygon.

    Args:
        polygon: Corners in metres.
    Returns:
        Centroid in metres (mean of the corners for a degenerate polygon).
    """
    a = _signed_area(polygon)
    if abs(a) < 1e-9:
        return tuple(np.mean(polygon, axis=0).tolist())
    cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        f = x1 * y2 - x2 * y1
        cx, cy = cx + (x1 + x2) * f, cy + (y1 + y2) * f
    return cx / (6 * a), cy / (6 * a)


def nearest_parts(polygon: list[Point], centres: dict[str, Point]) -> dict[str, list[Point]]:
    """Cut a polygon so that every point goes to the nearest centre (Voronoi cells, clipped).

    Args:
        polygon: Corners in metres.
        centres: Name -> centre in metres.
    Returns:
        Name -> its part of the polygon in metres; names whose part is empty are left out.
    """
    parts = {}
    for name, centre in centres.items():
        part = list(polygon)
        for other, other_centre in centres.items():
            if other != name:
                part = _clip(part, np.asarray(centre), np.asarray(other_centre))
        if len(part) >= 3:
            parts[name] = part
    return parts


def _signed_area(polygon: Sequence[Point]) -> float:
    return 0.5 * sum(
        x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(polygon, [*polygon[1:], polygon[0]])
    )


def _covers(hull: list[Point], polygon: list[Point]) -> bool:
    # every vertex left of every edge of the counter-clockwise hull
    a = np.asarray(hull)
    b = np.roll(a, -1, axis=0)
    p = np.asarray(polygon)[:, None, :]
    cross = (b - a)[None, :, 0] * (p - a)[..., 1] - (b - a)[None, :, 1] * (p - a)[..., 0]
    return bool((cross >= 0).all())


def _area(polygon: Sequence[Point]) -> float:
    return abs(_signed_area(polygon))


def _half_hull(points: list[Point]) -> list[Point]:
    out: list[Point] = []
    for p in points:
        while len(out) >= 2 and _cross(out[-2], out[-1], p) <= 0:
            out.pop()
        out.append(p)
    return out[:-1]


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _clip(polygon: list[Point], keep: np.ndarray, other: np.ndarray) -> list[Point]:
    # Sutherland-Hodgman against the half-plane of points nearer to keep than to other
    mid, normal = (keep + other) / 2, other - keep
    side = [float(np.dot(np.asarray(p) - mid, normal)) for p in polygon]
    out: list[Point] = []
    for i, point in enumerate(polygon):
        prev, s_prev, s_here = polygon[i - 1], side[i - 1], side[i]
        if (s_here <= 0) != (s_prev <= 0):
            t = s_prev / (s_prev - s_here)
            cut = np.asarray(prev) + t * (np.asarray(point) - np.asarray(prev))
            out.append((round(float(cut[0]), 3), round(float(cut[1]), 3)))
        if s_here <= 0:
            out.append(point)
    return out
