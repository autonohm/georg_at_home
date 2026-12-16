"""2D world from a map YAML (same format as pkg_slam/maps): walls as line segments.

No ROS in here, so it can be tested with plain pytest.

- ``boundary`` polygon: the arena edge; outside is blocked
- ``obstacle`` polygon: solid
- any other polygon type: only its edges block (thin wall)
"""

import math
from collections.abc import Sequence

import numpy as np
import yaml

Point = tuple[float, float]
Segment = tuple[Point, Point]


def _edges(points: list[Point]) -> list[Segment]:
    return [(points[i], points[(i + 1) % len(points)]) for i in range(len(points))]


def _inside(p: Point, poly: list[Point]) -> bool:
    """Even-odd rule."""
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in _edges(poly):
        if (y1 > y) != (y2 > y):
            if x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


def _dist_point_segment(p: Point, seg: Segment) -> float:
    (x, y), ((x1, y1), (x2, y2)) = p, seg
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


class World:
    """Collision geometry and named destinations in metres."""

    def __init__(
        self,
        boundary: list[Point],
        solids: list[list[Point]],
        walls: list[list[Point]],
        objects: dict,
    ) -> None:
        """Collect polygon edges for collision and lidar queries.

        Args:
            boundary: Outer polygon in metres.
            solids: Occupied polygons in metres.
            walls: Thin wall polygons in metres.
            objects: Named destination coordinates.
        """
        self.boundary = boundary
        self.solids = solids
        self.walls = walls
        self.objects = objects
        self.segments: list[Segment] = []
        for poly in ([boundary] if boundary else []) + solids + walls:
            self.segments += _edges(poly)

    @classmethod
    def from_yaml(cls, path: str) -> "World":
        """Load geometry and named destinations from a map file.

        Args:
            path: Path to a map YAML.
        Returns:
            World in map coordinates.
        """
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        boundary, solids, walls = [], [], []
        for poly in data.get("polygons") or []:
            pts = [(float(p[0]), float(p[1])) for p in poly.get("points") or []]
            if len(pts) < 2:
                continue
            kind = poly.get("type", "")
            if kind == "boundary":
                boundary = pts
            elif kind == "obstacle":
                solids.append(pts)
            elif kind == "furniture":
                continue  # only names the furniture; its real shape is among the obstacles
            else:
                walls.append(pts)
        objects = {
            name: tuple(o["position"][:2])
            for name, o in (data.get("objects") or {}).items()
            if "position" in o
        }
        return cls(boundary, solids, walls, objects)

    def is_free(self, p: Point, radius: float = 0.0) -> bool:
        """Check whether a circular footprint fits.

        Args:
            p: Centre in metres.
            radius: Footprint radius in metres.
        Returns:
            True for a collision-free footprint inside the arena.
        """
        if self.boundary and not _inside(p, self.boundary):
            return False
        if any(_inside(p, poly) for poly in self.solids):
            return False
        return all(_dist_point_segment(p, s) > radius for s in self.segments)

    def raycast(self, origin: Point, angle: float, max_range: float) -> float:
        """Cast a single lidar beam.

        Args:
            origin: Sensor position in metres.
            angle: World heading in radians.
            max_range: Sensor range in metres.
        Returns:
            Distance in metres, or infinity if no wall is in range.
        """
        return self.raycast_many(origin, [angle], max_range)[0]

    def raycast_many(self, origin: Point, angles: Sequence[float], max_range: float) -> list[float]:
        """Intersect a fan of beams with all wall segments.

        Args:
            origin: Sensor position in metres.
            angles: World headings in radians.
            max_range: Sensor range in metres.
        Returns:
            One distance in metres per beam, or infinity beyond range.
        """
        if not self.segments:
            return [math.inf] * len(angles)
        seg = np.asarray(self.segments, dtype=float)  # (S, 2, 2)
        a = np.asarray(angles, dtype=float)[:, None]  # (A, 1)
        dx, dy = np.cos(a), np.sin(a)
        x1, y1 = seg[:, 0, 0][None, :], seg[:, 0, 1][None, :]
        sx, sy = (seg[:, 1, 0] - seg[:, 0, 0])[None, :], (seg[:, 1, 1] - seg[:, 0, 1])[None, :]
        denom = dx * sy - dy * sx
        qx, qy = x1 - origin[0], y1 - origin[1]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (qx * sy - qy * sx) / denom
            u = (qx * dy - qy * dx) / denom
        hit = (np.abs(denom) > 1e-12) & (t > 0) & (u >= 0) & (u <= 1)
        t = np.where(hit, t, np.inf).min(axis=1)
        return [float(v) if v <= max_range else math.inf for v in t]

    def scan(self, x: float, y: float, yaw: float, n: int, max_range: float) -> list[float]:
        """Scan a full turn around the sensor.

        Args:
            x: Map x in metres.
            y: Map y in metres.
            yaw: Heading in radians.
            n: Beam count.
            max_range: Sensor range in metres.
        Returns:
            Beam distances starting at minus pi relative to the heading.
        """
        step = 2 * math.pi / n
        return self.raycast_many((x, y), [yaw - math.pi + i * step for i in range(n)], max_range)
