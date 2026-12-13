"""Tests for the object memory."""

from object_memory.core import Observation, merge, select

RADIUS_M = 0.3


def test_repeated_detections_of_one_object_are_averaged():
    memory = []
    merge(memory, [Observation("bottle", 1.0, 2.0, 0.7, 1.0)], RADIUS_M)
    merge(memory, [Observation("bottle", 1.2, 2.0, 0.7, 2.0)], RADIUS_M)
    assert len(memory) == 1
    assert (round(memory[0].x, 3), memory[0].count, memory[0].last_seen_s) == (1.1, 2, 2.0)


def test_far_apart_or_other_class_are_new_objects():
    memory = []
    seen = [
        Observation("bottle", 1.0, 2.0, 0.7, 1.0),
        Observation("bottle", 3.0, 2.0, 0.7, 1.0),
        Observation("mug", 1.0, 2.0, 0.7, 1.0),
    ]
    merge(memory, seen, RADIUS_M)
    assert [m.class_id for m in memory] == ["bottle", "bottle", "mug"]


def test_select_filters_and_sorts_most_recent_first():
    memory = []
    merge(memory, [Observation("bottle", 1.0, 2.0, 0.7, 1.0)], RADIUS_M)
    merge(memory, [Observation("bottle", 5.0, 2.0, 0.7, 9.0)], RADIUS_M)
    merge(memory, [Observation("mug", 1.0, 2.0, 0.7, 5.0)], RADIUS_M)
    assert [m.x for m in select(memory, ["bottle"])] == [5.0, 1.0]
    assert len(select(memory, [])) == 3
