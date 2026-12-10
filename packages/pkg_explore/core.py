"""Measure exploration from a ground-truth track and an occupancy grid.

- reachable_cells: finds connected free space from the start.
- coverage: counts the reachable cells observed on the map.
- path_length_m and stuck_s: summarize the ground-truth track.
"""

import math
from collections import deque
from collections.abc import Callable, Sequence

CELL_M = 0.1
STUCK_WINDOW_S = 30.0
STUCK_MOVE_M = 0.2

Point = tuple[float, float]
Cell = tuple[int, int]
Track = list[tuple[float, float, float]]


def reachable_cells(
    start: Point, is_free: Callable[[Point], bool], raycast: Callable[[Point, float, float], float]
) -> list[Point]:
    """Find free cells connected to the start, respecting thin walls.

    Args:
        start: Start position in metres.
        is_free: Tests whether a candidate cell centre is free.
        raycast: Measures distance to a wall from a position, angle and maximum range.

    Returns:
        Centres of the connected cells in metres.
    """
    first = (round(start[0] / CELL_M), round(start[1] / CELL_M))
    seen, todo = {first}, deque([first])
    while todo:
        for cell in _open_neighbours(todo.popleft(), is_free, raycast):
            if cell not in seen:
                seen.add(cell)
                todo.append(cell)
    return [(i * CELL_M, j * CELL_M) for i, j in seen]


def coverage(
    cells: list[Point], origin: Point, resolution: float, size: Cell, data: Sequence[int]
) -> float:
    """Measure what fraction of connected cells the map classifies.

    Args:
        cells: Centres of connected cells in metres.
        origin: Map origin in metres.
        resolution: Map resolution in metres per cell.
        size: Map width and height in cells.
        data: Row-major occupancy values, with -1 for unknown cells.

    Returns:
        Fraction of cell centres classified as free or occupied.
    """
    known = 0
    for x, y in cells:
        col = math.floor((x - origin[0]) / resolution)
        row = math.floor((y - origin[1]) / resolution)
        if 0 <= col < size[0] and 0 <= row < size[1]:
            known += data[row * size[0] + col] >= 0
    return known / len(cells)


def path_length_m(track: Track) -> float:
    """Measure the length of the driven path.

    Args:
        track: Ground-truth samples (seconds, x and y in metres).

    Returns:
        Path length in metres.
    """
    return sum(math.dist(a[1:], b[1:]) for a, b in zip(track, track[1:]))


def stuck_s(track: Track, until_s: float) -> float:
    """Count full windows with little displacement while exploration was active.

    Args:
        track: Ground-truth samples (seconds, x and y in metres).
        until_s: End of active exploration in seconds.

    Returns:
        Time in stationary windows in seconds.
    """
    total, start = 0.0, track[0]
    for sample in track:
        if sample[0] > until_s:
            break
        if sample[0] - start[0] >= STUCK_WINDOW_S:
            if math.dist(start[1:], sample[1:]) < STUCK_MOVE_M:
                total += STUCK_WINDOW_S
            start = sample
    return total


def _open_neighbours(
    cell: Cell, is_free: Callable[[Point], bool], raycast: Callable[[Point, float, float], float]
) -> list[Cell]:
    here = (cell[0] * CELL_M, cell[1] * CELL_M)
    steps = ((1, 0, 0.0), (-1, 0, math.pi), (0, 1, math.pi / 2), (0, -1, -math.pi / 2))
    return [
        (cell[0] + di, cell[1] + dj)
        for di, dj, angle in steps
        if is_free(((cell[0] + di) * CELL_M, (cell[1] + dj) * CELL_M))
        and raycast(here, angle, CELL_M) > CELL_M
    ]
