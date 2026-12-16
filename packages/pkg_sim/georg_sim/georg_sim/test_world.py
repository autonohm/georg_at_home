import math
import os

import pytest

from georg_sim.world import World

MAP = os.path.join(os.path.dirname(__file__), "..", "..", "..", "pkg_slam", "maps", "Nav_Test.yaml")


@pytest.fixture(scope="module", name="nav_world")
def nav_world_fixture() -> World:
    return World.from_yaml(MAP)


def square_world():
    box = [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]
    pillar = [(1.8, 1.8), (2.2, 1.8), (2.2, 2.2), (1.8, 2.2)]
    return World(box, [pillar], [], {})


def test_raycast_hits_the_nearest_wall():
    w = square_world()
    assert w.raycast((1.0, 2.0), 0.0, 10.0) == pytest.approx(0.8)  # pillar
    assert w.raycast((1.0, 2.0), math.pi, 10.0) == pytest.approx(1.0)  # left wall
    assert w.raycast((1.0, 2.0), 0.0, 0.5) == math.inf  # beyond range


def test_free_space_respects_walls_obstacles_and_radius():
    w = square_world()
    assert w.is_free((1.0, 1.0), 0.3)
    assert not w.is_free((2.0, 2.0))  # inside the pillar
    assert not w.is_free((5.0, 1.0))  # outside the arena
    assert not w.is_free((0.2, 1.0), 0.3)  # too close to the wall


def test_scan_has_one_range_per_beam():
    ranges = square_world().scan(1.0, 2.0, 0.0, 360, 10.0)
    assert len(ranges) == 360
    assert ranges[180] == pytest.approx(0.8)  # beam 180 points forward


def test_nav_test_map_loads_and_objects_are_reachable(nav_world):
    assert nav_world.boundary and nav_world.solids
    assert set(nav_world.objects) == {"Door", "Seat"}
    assert nav_world.is_free((1.0, 0.1), 0.25)  # default start pose of the simulator


def test_furniture_outlines_only_name_furniture_and_block_nothing(tmp_path):
    # the outline of an L-shaped sofa covers free floor; the real shape is in the obstacles
    world_file = tmp_path / "world.yaml"
    world_file.write_text(
        "polygons:\n- {name: Sofa, type: furniture, points: [[0, 0], [2, 0], [2, 2], [0, 2]]}\n"
    )
    world = World.from_yaml(str(world_file))
    assert world.is_free((1.0, 1.0), 0.3)
    assert world.raycast((1.0, 1.0), 0.0, 10.0) == math.inf
