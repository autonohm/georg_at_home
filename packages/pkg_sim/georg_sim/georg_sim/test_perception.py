"""Tests for perception.py: which scene objects the simulated camera sees (no ROS)."""

import math

from georg_sim.core import Pose
from georg_sim.perception import SceneObject, View, scene_objects, visible_objects
from georg_sim.world import World

VIEW = View(hfov_rad=math.radians(70.0), range_m=5.0, occlusion_margin_m=0.5)
# 10 m x 10 m room, a thin wall from (5, -1) to (5, 1), a table around (2, 3)
WORLD = World(
    boundary=[(-5.0, -5.0), (10.0, -5.0), (10.0, 10.0), (-5.0, 10.0)],
    solids=[[(1.8, 2.8), (2.2, 2.8), (2.2, 3.2), (1.8, 3.2)]],
    walls=[[(5.0, -1.0), (5.0, 1.0)]],
    objects={},
)
BOTTLE_AHEAD = SceneObject("Flasche_A", "bottle", 3.0, 0.5, 0.7, (0.07, 0.07, 0.26))
CUP_BEHIND_WALL = SceneObject("Tasse_B", "cup", 6.0, 0.0, 0.7, (0.08, 0.08, 0.1))
BOTTLE_ON_TABLE = SceneObject("Flasche_T", "bottle", 2.0, 3.0, 0.76, (0.07, 0.07, 0.26))
BOTTLE_BEHIND_ROBOT = SceneObject("Flasche_H", "bottle", -2.0, 0.0, 0.7, (0.07, 0.07, 0.26))


def test_scene_objects_reads_category_position_and_size():
    data = {
        "scene_objects": {
            "Flasche": {
                "category": "bottle",
                "position": [1.3, 2.65, 0.76],
                "dimensions_m": [1, 2, 3],
            },
            "Ohne": {"category": "cup"},
        }
    }
    assert scene_objects(data) == [SceneObject("Flasche", "bottle", 1.3, 2.65, 0.76, (1, 2, 3))]
    assert not scene_objects({})


def test_sees_object_in_front_but_not_behind_or_out_of_range():
    objects = [
        BOTTLE_AHEAD,
        BOTTLE_BEHIND_ROBOT,
        SceneObject("Fern", "cup", 0.0, 9.0, 0.7, (0, 0, 0)),
    ]
    seen = visible_objects(objects, Pose(0.0, 0.0, 0.0), WORLD, VIEW)
    assert [o.name for o in seen] == ["Flasche_A"]


def test_wall_hides_object_but_its_own_table_does_not():
    seen = visible_objects([CUP_BEHIND_WALL], Pose(0.0, 0.0, 0.0), WORLD, VIEW)
    assert not seen
    facing_table = Pose(2.0, 0.5, math.pi / 2)
    assert visible_objects([BOTTLE_ON_TABLE], facing_table, WORLD, VIEW) == [BOTTLE_ON_TABLE]


def test_turning_brings_object_into_view_and_sorts_by_distance():
    near = SceneObject("Nah", "bottle", 0.0, 1.0, 0.7, (0, 0, 0))
    far = SceneObject("Fern", "bottle", 0.0, 3.0, 0.7, (0, 0, 0))
    assert not visible_objects([near], Pose(0.0, 0.0, 0.0), WORLD, VIEW)
    assert visible_objects([far, near], Pose(0.0, 0.0, math.pi / 2), WORLD, VIEW) == [near, far]
