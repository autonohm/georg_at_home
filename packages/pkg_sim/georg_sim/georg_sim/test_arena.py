import math
from pathlib import Path

import mujoco
import numpy as np
import pytest
import yaml

from georg_sim import arena

SOFA = [  # three parts of one sofa and the arena boundary
    {"name": "Sofa", "type": "obstacle", "points": [[-3.0, -3.0], [-2.1, -3.0], [-2.1, -2.0]]},
    {"name": "Sofa#1", "type": "obstacle", "points": [[-3.0, -1.0], [-2.1, -0.8]]},
    {"name": "Sofa_001", "type": "obstacle", "points": [[1.0, 1.0], [1.5, 1.2]]},
    {"name": "Arena", "type": "boundary", "points": [[-4, -4], [4, -4], [4, 4], [-4, 4]]},
]


def test_parts_named_with_hash_suffix_form_one_box():
    boxes = arena.furniture_boxes(SOFA)
    assert boxes == {"Sofa": ((-3.0, -3.0), (-2.1, -0.8)), "Sofa_001": ((1.0, 1.0), (1.5, 1.2))}


def test_front_along_x_puts_the_depth_on_x():
    # prefab 2.4 m wide (local x), 0.8 m high (local y), 1.0 m deep (local z)
    placement = arena.placement(((-3.0, -3.0), (-2.1, -0.6)), (2.4, 0.8, 1.0), faces_deg=0)
    sx, sy, sz = placement.scale
    assert (sx, sz) == pytest.approx((1.0, 0.9))
    assert sy == pytest.approx(math.sqrt(0.9))


def test_front_along_y_puts_the_width_on_x_and_height_can_be_given():
    placement = arena.placement(((0, 0), (1.2, 0.5)), (0.6, 1.0, 0.25), faces_deg=270, height=2.0)
    assert placement.scale == pytest.approx((2.0, 2.0, 2.0))


def test_only_quarter_turns():
    with pytest.raises(ValueError):
        arena.placement(((0, 0), (1, 1)), (1, 1, 1), faces_deg=45)


@pytest.mark.parametrize("faces_deg", [0, 90, 180, 270])
def test_rotation_turns_y_up_and_the_front_to_the_facing(faces_deg):
    rot = arena.rotation(faces_deg)
    f = math.radians(faces_deg)
    assert rot @ [0, 1, 0] == pytest.approx([0, 0, 1])
    assert rot @ [0, 0, 1] == pytest.approx([math.cos(f), math.sin(f), 0], abs=1e-9)
    mat = np.zeros(9)
    mujoco.mju_quat2Mat(mat, np.array(arena.quaternion(faces_deg)))
    assert mat.reshape(3, 3) == pytest.approx(rot, abs=1e-9)


def test_position_centres_the_turned_prefab_on_the_box_and_on_the_base():
    lo, hi = np.array([-1.0, 0.2, -0.3]), np.array([1.0, 1.0, 0.5])  # local, y up
    pos = arena.position(((2.0, 3.0), (3.0, 5.0)), lo, hi, faces_deg=90, base_z=0.75)
    corners = np.array(
        [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    )
    world = corners @ arena.rotation(90).T + pos
    assert world[:, :2].min(0) + world[:, :2].max(0) == pytest.approx([5.0, 8.0])
    assert world[:, 2].min() == pytest.approx(0.75)


def test_frame_walls_surround_the_floor_with_inner_faces_on_its_edges():
    walls = arena.frame_walls(((0.0, 0.0), (4.0, 3.0)), thickness=0.1)
    inner = sorted(
        (round(c[0] - h[0], 3), round(c[0] + h[0], 3), round(c[1] - h[1], 3), round(c[1] + h[1], 3))
        for c, h in walls
    )
    assert len(walls) == 4
    assert (-0.1, 0.0, -0.1, 3.1) in inner  # west wall: inner face x = 0, overlaps the corners
    assert (-0.1, 4.1, 3.0, 3.1) in inner  # north wall: inner face y = 3


def test_furniture_table_uses_only_known_keys():
    # YAML 1.1 reads a bare "on" as true: a desk lamp then stood on the floor
    table = Path(__file__).parents[1] / "config" / "arena_furniture.yaml"
    furniture = yaml.safe_load(table.read_text(encoding="utf-8"))["furniture"]
    for entry in furniture.values():
        assert set(entry) <= {"prefab", "faces", "height", "stands_on"}
        assert entry.get("stands_on", next(iter(furniture))) in furniture
