import struct
import zlib

import numpy as np
import pytest

from camera_perception.core_eval import Placed, marked_costmap, match, objects_near, png


def test_match_pairs_same_class_within_radius_once():
    truth = [Placed("cup", 0.0, 0.0, 0.8), Placed("cup", 2.0, 0.0, 0.8), Placed("bowl", 5, 5, 0)]
    found = [
        Placed("cup", 0.1, 0.0, 0.8),
        Placed("cup", 0.0, 0.05, 0.8),  # second hit on the same cup
        Placed("bowl", 0.0, 0.0, 0.8),  # wrong class at the cup
    ]
    report = match(truth, found, radius_m=0.3)
    assert report["true_objects"] == 3 and report["found"] == 1
    assert report["recall"] == pytest.approx(1 / 3)
    assert report["mean_error_m"] == pytest.approx(0.05)
    assert report["false_positives"] == 2
    assert report["classes"]["cup"] == {"true": 2, "found": 1, "false_positives": 1}
    assert report["matches"] == [{"truth": 0, "found": 1, "error_m": pytest.approx(0.05)}]


def test_match_without_truth_has_no_recall():
    assert match([], [], radius_m=0.3)["recall"] is None


def test_objects_near_maps_categories_and_keeps_close_ones():
    scene = {
        "mug_1": {"category": "mug", "position": [1.0, 0.0, 0.8]},
        "mug_2": {"category": "mug", "position": [9.0, 0.0, 0.8]},
        "pen_1": {"category": "pen", "position": [1.0, 0.0, 0.8]},
    }
    near = objects_near(scene, {"mug": "cup"}, [(0.0, 0.0, 1.57)], radius_m=2.0)
    assert near == {"mug_1": Placed("cup", 1.0, 0.0, 0.8)}


def test_marked_costmap_greys_cost_and_paints_marks_north_up():
    cost = np.zeros((10, 10), dtype=np.int8)  # row 0 = south
    cost[0, 9], cost[0, 8] = 100, -1
    rgb = marked_costmap(cost, (0.0, 0.0), 1.0, [([Placed("cup", 1.5, 8.5, 0.0)], (255, 0, 0))])
    assert rgb.shape == (10, 10, 3)
    assert tuple(rgb[9, 9]) == (0, 0, 0)  # lethal, now in the bottom row
    assert tuple(rgb[9, 8]) == (160, 160, 160)  # unknown
    assert tuple(rgb[9, 5]) == (255, 255, 255)  # free
    assert tuple(rgb[1, 1]) == (255, 0, 0)  # mark near the top


def test_png_holds_the_pixels():
    rgb = np.arange(12, dtype=np.uint8).reshape(2, 2, 3)
    data = png(rgb)
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack(">II", data[16:24])
    length = struct.unpack(">I", data[33:37])[0]
    raw = zlib.decompress(data[41 : 41 + length])
    assert (width, height) == (2, 2)
    assert raw == b"\x00" + rgb[0].tobytes() + b"\x00" + rgb[1].tobytes()
