import math

import pytest

from sim_worlds.sage_walls import wall_boxes

WALL = {"thickness": 0.2, "height": 2.8, "location": [[0.0, 0.0], [4.0, 0.0]]}
DOOR = {
    "type": "DOOR",
    "thickness": 0.2,
    "profile": [[1.0, 0.0, 0.0], [1.0, 0.0, 2.0], [2.0, 0.0, 2.0], [2.0, 0.0, 0.0]],
}
WINDOW = {**DOOR, "type": "WINDOW"}


def test_a_wall_without_doors_is_one_box():
    (box,) = wall_boxes({"walls": [WALL], "holes": []})
    assert box.centre == pytest.approx((2.0, 0.0, 1.4))
    assert box.half == pytest.approx((2.0, 0.1, 1.4))
    assert box.yaw == pytest.approx(0.0)


def test_a_door_leaves_a_gap_with_a_lintel_above():
    boxes = wall_boxes({"walls": [WALL], "holes": [DOOR]})
    spans = sorted((b.centre[0] - b.half[0], b.centre[0] + b.half[0], b.centre[2]) for b in boxes)
    assert spans == pytest.approx([(0.0, 1.0, 1.4), (1.0, 2.0, 2.4), (2.0, 4.0, 1.4)])


def test_windows_and_doors_of_other_walls_keep_the_wall_closed():
    far_door = {**DOOR, "profile": [[x, 3.0, z] for x, _, z in DOOR["profile"]]}
    assert len(wall_boxes({"walls": [WALL], "holes": [WINDOW, far_door]})) == 1


def test_a_diagonal_wall_is_turned():
    diagonal = {**WALL, "location": [[0.0, 0.0], [1.0, 1.0]]}
    (box,) = wall_boxes({"walls": [diagonal]})
    assert box.yaw == pytest.approx(math.pi / 4)
    assert box.half[0] == pytest.approx(math.sqrt(2) / 2)
