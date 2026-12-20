"""Tests for scene_object.py: objects of a map YAML (no ROS)."""

from sim_worlds.scene_object import SceneObject, scene_objects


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
