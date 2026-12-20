"""Which places a round robot can drive to in a 2D world. Pure logic, no ROS.

- reachable: grid search over cells that keep the robot radius clear of every edge
"""

from collections import deque

import numpy as np

from sim_worlds.world import Point, World


def reachable(
    world: World, start: Point, goals: dict[str, Point], radius: float, cell: float = 0.1
) -> dict[str, bool]:
    """Which goals a round robot can drive to from the start (search over free grid cells).

    A cell is free if no wall or obstacle edge is closer than the radius; the search cannot
    jump over an edge because the radius is larger than half a cell.

    Args:
        world: Walls and obstacles.
        start: Start position in metres.
        goals: Name -> position in metres.
        radius: Robot radius in metres (half the width that must pass a door).
        cell: Grid step in metres, at most twice the radius.
    Returns:
        Name -> True if free cells connect the start with the goal.
    """
    seg = np.asarray(world.segments, dtype=float)
    lo, hi = seg.reshape(-1, 2).min(0), seg.reshape(-1, 2).max(0)
    origin = np.asarray(start, dtype=float)

    def free(c: tuple[int, int]) -> bool:
        p = origin + np.asarray(c) * cell
        return bool((lo <= p).all() and (p <= hi).all() and _clearance(seg, p) > radius)

    seen, queue = {(0, 0)}, deque([(0, 0)] if free((0, 0)) else [])
    while queue:
        i, j = queue.popleft()
        for c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if c not in seen and free(c):
                seen.add(c)
                queue.append(c)
    cells = {
        n: tuple(np.round((np.asarray(g) - origin) / cell).astype(int)) for n, g in goals.items()
    }
    return {n: c in seen and free(c) for n, c in cells.items()}


def _clearance(seg: np.ndarray, p: np.ndarray) -> float:
    a, ab = seg[:, 0], seg[:, 1] - seg[:, 0]
    t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(a + t[:, None] * ab - p, axis=1).min())
