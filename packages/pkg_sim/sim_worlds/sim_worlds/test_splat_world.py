import numpy as np
import pytest
import yaml

from sim_worlds import splat_world
from sim_worlds.map_yaml import dump_map
from sim_worlds.world import World

FLOOR_Z = -0.3  # splat height of the floor in the synthetic scans
OPAQUE = 0.9


def _box(lo: tuple, hi: tuple, step: float = 0.05) -> np.ndarray:
    axes = [np.arange(a + step / 2, b, step) for a, b in zip(lo, hi)]
    return np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)


def _scan(*boxes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    xyz = np.vstack(boxes)
    return xyz, np.full(len(xyz), OPAQUE)


def _floor(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    return _box((x0, y0, FLOOR_Z - 0.025), (x1, y1, FLOOR_Z + 0.025))  # one layer at FLOOR_Z


def _block(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    """Shelf from the floor to 1.5 m above it."""
    return _box((x0, y0, FLOOR_Z + 0.05), (x1, y1, FLOOR_Z + 1.5), 0.05)


def test_occupancy_marks_cells_with_enough_points():
    xy = np.array([[0.01, 0.01], [0.05, 0.02], [0.09, 0.09], [0.25, 0.15]])
    cells = splat_world.occupancy(xy, (0.0, 0.0, 0.5, 0.3), 0.1, 2)
    assert cells.shape == (5, 3)
    assert cells[0, 0] and cells.sum() == 1  # the lone point in cell (2, 1) is a floater


def test_floor_extent_is_the_densely_scanned_floor():
    stray = _box((9.0, 9.0, FLOOR_Z - 0.05), (9.2, 9.2, FLOOR_Z + 0.05), 0.1)  # 4 Gaussians
    ceiling = _box((-3.0, -3.0, 2.5), (8.0, 8.0, 2.6), 0.1)
    xyz, opacity = _scan(_floor(0.0, 0.0, 4.0, 3.0), stray, ceiling)
    assert splat_world.floor_extent(xyz, opacity, FLOOR_Z) == pytest.approx((0.0, 0.0, 4.0, 3.0))


def test_rectangles_cover_exactly_the_occupied_cells():
    cells = np.zeros((4, 3), dtype=bool)
    cells[0:3, 0] = True  # L shape: a row of three and a column of two on its left end
    cells[0, 1:3] = True
    rects = splat_world.rectangles(cells, (1.0, -1.0), 0.5)
    assert len(rects) == 2
    covered = np.zeros_like(cells)
    for rect in rects:
        (x0, y0), (x1, y1) = rect[0], rect[2]
        covered[round((x0 - 1.0) / 0.5) : round((x1 - 1.0) / 0.5),
                round((y0 + 1.0) / 0.5) : round((y1 + 1.0) / 0.5)] = True  # fmt: skip
    assert (covered == cells).all()


def test_obstacles_come_from_opaque_gaussians_in_the_band_above_the_floor():
    lamp = _box((1.0, 1.0, FLOOR_Z + 2.0), (1.5, 1.5, FLOOR_Z + 2.2))
    xyz, opacity = _scan(_floor(0.0, 0.0, 4.0, 3.0), _block(2.0, 1.0, 2.5, 2.0), lamp)
    ghost = _block(0.5, 0.5, 1.0, 1.0)
    xyz, opacity = np.vstack([xyz, ghost]), np.concatenate([opacity, np.full(len(ghost), 0.2)])
    polygons = splat_world.obstacles(xyz, opacity, FLOOR_Z, (0.0, 0.0, 4.0, 3.0))
    world = World([], polygons, [], {})
    assert not world.is_free((2.25, 1.5))  # the shelf
    for free in [(1.25, 1.25), (0.75, 0.75), (1.0, 2.5)]:  # under the lamp, the ghost, the floor
        assert world.is_free(free)


def test_world_doc_has_the_splat_the_room_and_only_reachable_places():
    shelf = _block(2.0, 1.5, 4.0, 2.5)
    fence = np.vstack([_block(4.0, 0.0, 4.1, 1.5), _block(4.0, 1.4, 6.0, 1.5)])  # closes SO
    xyz, opacity = _scan(_floor(0.0, 0.0, 6.0, 4.0), shelf, fence)
    doc = splat_world.world_doc(xyz, opacity, FLOOR_Z, "/root/splats/room.ply")
    assert doc["camera_splat"] == "/root/splats/room.ply"
    assert doc["camera_splat_floor_z"] == FLOOR_Z
    assert "camera_scene" not in doc
    world_file = yaml.safe_load(dump_map(doc))
    rand = next(p for p in world_file["polygons"] if p["type"] == "boundary")
    assert rand["points"] == [[0.0, 0.0], [6.0, 0.0], [6.0, 4.0], [0.0, 4.0]]
    world = World(
        [tuple(p) for p in rand["points"]],
        [[tuple(p) for p in poly["points"]] for poly in world_file["polygons"][1:]],
        [],
        {},
    )
    places = {n: tuple(o["position"]) for n, o in world_file["objects"].items()}
    assert "Ecke_SO" not in places and {"Mitte", "Ecke_SW", "Ecke_NW", "Start"} <= set(places)
    assert places["Start"] == places["Mitte"]
    assert not world.is_free((3.0, 2.0))  # the shelf blocks
    assert all(world.is_free(p, splat_world.PLACE_CLEARANCE_M) for p in places.values())
