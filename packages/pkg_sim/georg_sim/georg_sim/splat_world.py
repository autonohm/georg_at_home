#!/usr/bin/env python3
"""Turn a 3D Gaussian Splatting scan of a room into a world of the simulation (P6).

    python3 -m georg_sim.splat_world <splat.ply> <map.yaml> --floor-z -0.275

- floor_extent: rectangle of the floor that the scan covers densely
- obstacles: opaque Gaussians in a height band above the floor as obstacle rectangles
- occupancy, rectangles: occupancy grid of points, its cells merged into few rectangles
- world_doc: map YAML with the obstacles, the reachable places and the splat for the camera
"""

import argparse
from pathlib import Path

import numpy as np

from georg_sim import molmo
from georg_sim.map_yaml import dump_map
from georg_sim.reach import reachable
from georg_sim.world import Point, World

Box = tuple[float, float, float, float]  # x0, y0, x1, y1 in metres

MIN_OPACITY = 0.5  # more transparent Gaussians are haze, not surfaces
FLOOR_BAND_M = 0.05  # Gaussians this close to the floor height are floor
FLOOR_CELL_M = 0.5
MIN_FLOOR_GAUSSIANS = 16  # per floor cell; fewer are a stray piece of an unscanned floor
# up to 1 m like the MolmoSpaces worlds; from 0.1 m because the scanned floor is that rough
BLOCKING_BAND_M = (0.1, 1.0)
CELL_M = 0.1
MIN_GAUSSIANS = 3  # per cell; fewer are floaters
CORNER_M = 2.5  # side of the square in each corner of the floor that gets a place
PLACE_CLEARANCE_M = 0.5
ROBOT_RADIUS_M = 0.45  # half of Georg's 0.70 m width (arms) + 0.10 m, as in molmo_world
START = "Mitte"


def occupancy(xy: np.ndarray, area: Box, cell_m: float, min_count: int) -> np.ndarray:
    """Mark the grid cells of an area that hold enough points.

    Args:
        xy: (N, 2) points in metres; points outside the area are ignored.
        area: Grid area in metres, its sides multiples of the cell size.
        cell_m: Cell side in metres.
        min_count: Fewest points in an occupied cell.
    Returns:
        Occupied cells, indexed [x, y] from the lower-left corner of the area.
    """
    x0, y0, x1, y1 = area
    bins = (round((x1 - x0) / cell_m), round((y1 - y0) / cell_m))
    counts, _, _ = np.histogram2d(xy[:, 0], xy[:, 1], bins=bins, range=((x0, x1), (y0, y1)))
    return counts >= min_count


def floor_extent(xyz: np.ndarray, opacity: np.ndarray, floor_z: float) -> Box:
    """Find the floor rectangle that the scan covers densely; beyond it the splat is blurry.

    Args:
        xyz: (N, 3) Gaussian centres in splat metres.
        opacity: (N,) Gaussian opacities, 0..1.
        floor_z: Height of the floor in splat metres.
    Returns:
        Floor rectangle in metres, on a grid of FLOOR_CELL_M.
    """
    floor = xyz[(opacity > MIN_OPACITY) & (np.abs(xyz[:, 2] - floor_z) < FLOOR_BAND_M), :2]
    lo = np.floor(floor.min(axis=0) / FLOOR_CELL_M) * FLOOR_CELL_M
    hi = np.ceil(floor.max(axis=0) / FLOOR_CELL_M) * FLOOR_CELL_M
    i, j = np.nonzero(occupancy(floor, (*lo, *hi), FLOOR_CELL_M, MIN_FLOOR_GAUSSIANS))
    corners = lo + FLOOR_CELL_M * np.array([[i.min(), j.min()], [i.max() + 1, j.max() + 1]])
    return tuple(round(float(v), 3) for v in corners.ravel())


def rectangles(cells: np.ndarray, origin: Point, cell_m: float) -> list[list[Point]]:
    """Merge occupied cells into rectangles: runs along x, stacked while equal along y.

    Args:
        cells: Occupied cells, indexed [x, y].
        origin: Lower-left corner of cell [0, 0] in metres.
        cell_m: Cell side in metres.
    Returns:
        Rectangles counter-clockwise in metres; together they cover exactly the occupied cells.
    """
    done, started = [], {}
    for j in range(cells.shape[1] + 1):
        runs = _runs(cells[:, j]) if j < cells.shape[1] else set()
        for run in set(started) - runs:
            done.append((*run, started.pop(run), j))
        for run in runs - set(started):
            started[run] = j
    x0, y0 = origin
    return [
        _rectangle((x0 + i0 * cell_m, y0 + j0 * cell_m), (x0 + i1 * cell_m, y0 + j1 * cell_m))
        for i0, i1, j0, j1 in sorted(done)
    ]


def obstacles(xyz: np.ndarray, opacity: np.ndarray, floor_z: float, area: Box) -> list[list[Point]]:
    """Turn the opaque Gaussians in the blocking band above the floor into obstacle rectangles.

    Args:
        xyz: (N, 3) Gaussian centres in splat metres.
        opacity: (N,) Gaussian opacities, 0..1.
        floor_z: Height of the floor in splat metres.
        area: Floor rectangle in metres; obstacles outside it are left out.
    Returns:
        Obstacle rectangles counter-clockwise in metres.
    """
    height = xyz[:, 2] - floor_z
    solid = (opacity > MIN_OPACITY) & (height > BLOCKING_BAND_M[0]) & (height < BLOCKING_BAND_M[1])
    return rectangles(occupancy(xyz[solid, :2], area, CELL_M, MIN_GAUSSIANS), area[:2], CELL_M)


def world_doc(xyz: np.ndarray, opacity: np.ndarray, floor_z: float, splat: str) -> dict:
    """Assemble the map YAML of a scanned room: floor as boundary, obstacles, reachable places.

    Args:
        xyz: (N, 3) Gaussian centres in splat metres.
        opacity: (N,) Gaussian opacities, 0..1.
        floor_z: Height of the floor in splat metres; the map floor is z = 0.
        splat: Splat file the camera renders, as a path inside the sim container.
    Returns:
        Data for georg_sim.map_yaml.dump_map.
    """
    area = floor_extent(xyz, opacity, floor_z)
    boundary = _rectangle(area[:2], area[2:])
    polygons = obstacles(xyz, opacity, floor_z, area)
    world = World(boundary, polygons, [], {})
    places = molmo.room_places(_place_areas(area), world, PLACE_CLEARANCE_M)
    enterable = reachable(world, places[START], places, ROBOT_RADIUS_M)
    places = {name: spot for name, spot in places.items() if enterable[name]}
    doc = molmo.world_yaml(polygons, places, START, {}, "")
    del doc["camera_scene"]
    doc["map"]["source"] = f"pkg_sim georg_sim.splat_world ({Path(splat).name})"
    rand = {"name": "Rand", "type": "boundary", "frame": "map", "points": [*map(list, boundary)]}
    doc["polygons"].insert(0, rand)
    return doc | {"camera_splat": splat, "camera_splat_floor_z": floor_z}


def build(splat: str, out: Path, floor_z: float) -> None:
    """Load a splat and write its map YAML.

    Args:
        splat: Splat file (.ply), as a path inside the sim container.
        out: Map YAML to write.
        floor_z: Height of the floor in splat metres.
    """
    # torch, which gaussian_renderer imports, exists only in the splat image
    from gaussian_renderer.core.util_gau import load_ply  # pylint: disable=import-outside-toplevel

    gaussians = load_ply(splat)
    xyz, opacity = np.asarray(gaussians.xyz), np.asarray(gaussians.opacity).reshape(-1)
    header = f"# Generated by georg_sim.splat_world from {Path(splat).name}.\n"
    out.write_text(header + dump_map(world_doc(xyz, opacity, floor_z, splat)), encoding="utf-8")


def _place_areas(area: Box) -> list[dict]:
    # in the room format of the ProcTHOR houses, which molmo.room_places reads (x/z: floor)
    x0, y0, x1, y1 = area
    squares = {
        START: area,
        "Ecke_SW": (x0, y0, x0 + CORNER_M, y0 + CORNER_M),
        "Ecke_SO": (x1 - CORNER_M, y0, x1, y0 + CORNER_M),
        "Ecke_NO": (x1 - CORNER_M, y1 - CORNER_M, x1, y1),
        "Ecke_NW": (x0, y1 - CORNER_M, x0 + CORNER_M, y1),
    }
    return [
        {"roomType": name, "floorPolygon": [{"x": x, "z": y} for x, y in _rectangle(b[:2], b[2:])]}
        for name, b in squares.items()
    ]


def _runs(row: np.ndarray) -> set[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(int), [0]))))
    return {(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2])}


def _rectangle(lo: Point, hi: Point) -> list[Point]:
    (x0, y0), (x1, y1) = (tuple(round(float(v), 3) for v in p) for p in (lo, hi))
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def main() -> None:
    """Parse the command line and write the map YAML."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("splat", help="splat file as the sim container sees it (/root/splats/…)")
    parser.add_argument("out", type=Path, help="map YAML to write, e.g. in pkg_slam/maps")
    parser.add_argument("--floor-z", type=float, required=True, help="floor height in the splat")
    args = parser.parse_args()
    build(args.splat, args.out, args.floor_z)
    print(args.out)


if __name__ == "__main__":
    main()
