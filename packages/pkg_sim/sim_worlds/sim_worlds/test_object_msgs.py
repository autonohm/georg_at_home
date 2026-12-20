"""Check that scene objects survive the trip through vision_msgs."""

from sim_worlds.object_msgs import from_detections, to_detections
from sim_worlds.scene_object import SceneObject


def test_objects_come_back_unchanged_from_a_detection_array():
    cup = SceneObject("cup_1", "cup", 1.0, 2.0, 0.8, (0.08, 0.08, 0.1))
    array = to_detections([cup], "map", None)
    assert array.header.frame_id == "map"
    assert array.detections[0].results[0].hypothesis.class_id == "cup"
    assert from_detections(array) == [cup]
