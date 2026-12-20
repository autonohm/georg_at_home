"""Occupancy image of an InteriorGS apartment as obstacles of the simulation (P6b).

The dataset rasters everything 0.1 to 1.0 m above the floor at 5 cm per pixel; door frames
and half-open leaves make a 0.8 m door only 0.6 to 0.7 m wide there, too narrow for Georg.
No ROS in here.

- carve_doors: doors cut free to the width of their hole; swing doors with the area their leaf
  sweeps, sliding doors only in the wall (opened fully, not half as in the scan)
- obstacles: every cell that is not free as rectangles in metres
- reach_map, in_reach: where a round robot can drive from a start, on the pixels themselves
  (a grid search in metres misses gaps that are only a few centimetres wider than the robot)
"""

from collections import deque

import numpy as np

from sim_worlds.splat_world import rectangles
from sim_worlds.world import Point

FREE = 255  # occupancy.png: 255 free, 127 unknown, 0 occupied
SWING_DOOR_MAX_M = 1.0  # wider DOOR holes are sliding doors, their panels run in the wall
FRAME_MARGIN_M = 0.1  # a sliding door is cut this far beyond the wall faces (frames, rails)


def carve_doors(occupancy: np.ndarray, meta: dict, holes: list[dict]) -> np.ndarray:
    """Free the holes of the doors; for swing doors also the area their leaves sweep.

    Leaves and panels stand half open in the scan; a swept area has no furniture by design.

    Args:
        occupancy: occupancy.png as array; row = y up from ``lower``, column = x down from ``upper``.
        meta: occupancy.json (``scale`` in metres per pixel, ``upper``, ``lower`` in metres).
        holes: ``holes`` of structure.json (type, thickness, profile corners x/y/z in metres).
    Returns:
        A copy of the image with the doors free.
    """
    x, y = _cell_centres(occupancy.shape, meta)
    out = occupancy.copy()
    for hole in (h for h in holes if h["type"] == "DOOR"):
        corners = np.asarray(hole["profile"], dtype=float)[:, :2]
        a = corners[0]
        b = corners[np.argmax(np.linalg.norm(corners - a, axis=1))]
        width = float(np.linalg.norm(b - a))
        along = (b - a) / width
        u = (x - a[0]) * along[0] + (y - a[1]) * along[1]
        v = (y - a[1]) * along[0] - (x - a[0]) * along[1]
        swing = width <= SWING_DOOR_MAX_M
        depth = width if swing else float(hole["thickness"]) / 2 + FRAME_MARGIN_M
        out[(u >= 0) & (u <= width) & (np.abs(v) <= depth)] = FREE
    return out


def obstacles(occupancy: np.ndarray, meta: dict) -> list[list[Point]]:
    """Turn every cell of the occupancy image that is not free into obstacle rectangles.

    Args:
        occupancy: occupancy.png as array; row = y up from ``lower``, column = x down from ``upper``.
        meta: occupancy.json (``scale`` in metres per pixel, ``upper``, ``lower`` in metres).
    Returns:
        Rectangles counter-clockwise in metres.
    """
    scale = float(meta["scale"])
    cells = (occupancy != FREE)[:, ::-1].T  # indexed [x, y] from the lower-left corner
    origin = (float(meta["upper"][0]) - occupancy.shape[1] * scale, float(meta["lower"][1]))
    return rectangles(cells, origin, scale)


def reach_map(occupancy: np.ndarray, meta: dict, start: Point, radius_m: float) -> np.ndarray:
    """Mark the pixels a round robot can drive its centre to from the start.

    Args:
        occupancy: occupancy.png as array (see obstacles).
        meta: occupancy.json.
        start: Start in metres.
        radius_m: Robot radius in metres; every pixel centre this close must be free.
    Returns:
        Boolean image, True where the robot's centre can go.
    """
    clear = _clearance(occupancy == FREE, radius_m / float(meta["scale"]))
    seen = np.zeros_like(clear)
    first = _pixel(meta, start, clear.shape)
    if first is None or not clear[first]:
        return seen
    seen[first], queue = True, deque([first])
    while queue:
        row, col = queue.popleft()
        for nxt in ((row + 1, col), (row - 1, col), (row, col + 1), (row, col - 1)):
            inside = 0 <= nxt[0] < clear.shape[0] and 0 <= nxt[1] < clear.shape[1]
            if inside and clear[nxt] and not seen[nxt]:
                seen[nxt] = True
                queue.append(nxt)
    return seen


def in_reach(reach: np.ndarray, meta: dict, point: Point) -> bool:
    """Look up a point in a reach map.

    Args:
        reach: Result of reach_map.
        meta: occupancy.json of the same image.
        point: Point in metres.
    Returns:
        True if the robot's centre can drive there.
    """
    pixel = _pixel(meta, point, reach.shape)
    return pixel is not None and bool(reach[pixel])


def _cell_centres(shape: tuple, meta: dict) -> tuple[np.ndarray, np.ndarray]:
    scale = float(meta["scale"])
    rows, cols = np.indices(shape)
    return float(meta["upper"][0]) - (cols + 0.5) * scale, float(meta["lower"][1]) + (
        rows + 0.5
    ) * scale


def _clearance(free: np.ndarray, radius_px: float) -> np.ndarray:
    # True where every pixel within the radius is free
    clear = free.copy()
    k = int(radius_px)
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            if dx * dx + dy * dy <= radius_px * radius_px:
                clear &= _shifted(free, dy, dx)
    return clear


def _pixel(meta: dict, point: Point, shape: tuple) -> tuple[int, int] | None:
    scale = float(meta["scale"])
    row = int(np.floor((point[1] - float(meta["lower"][1])) / scale))
    col = int(np.floor((float(meta["upper"][0]) - point[0]) / scale))
    return (row, col) if 0 <= row < shape[0] and 0 <= col < shape[1] else None


def _shifted(image: np.ndarray, dy: int, dx: int) -> np.ndarray:
    # out[r, c] = image[r + dy, c + dx]; False beyond the border
    out = np.zeros_like(image)
    h, w = image.shape
    out[max(-dy, 0) : h - max(dy, 0), max(-dx, 0) : w - max(dx, 0)] = image[
        max(dy, 0) : h - max(-dy, 0), max(dx, 0) : w - max(-dx, 0)
    ]
    return out
