"""Tests for the pure parts of NavigatePlace and the perception tasks."""

import math

from vision_msgs.msg import Detection3D, Detection3DArray, ObjectHypothesisWithPose

from georg_task_manager.tasks.navigate_place import (
    Spot,
    confirm_request,
    facing_pose,
    turn_to_look_at,
)
from georg_task_manager.tasks.perception import SeenObject, seen_objects


def _detection(class_id: str, x: float, y: float) -> Detection3D:
    hypothesis = ObjectHypothesisWithPose()
    hypothesis.hypothesis.class_id = class_id
    hypothesis.pose.pose.position.x, hypothesis.pose.pose.position.y = x, y
    return Detection3D(results=[hypothesis])


def test_facing_pose_looks_along_the_way():
    assert facing_pose((0.0, 0.0, 90.0), Spot("A", (1.0, 1.0))) == (1.0, 1.0, 45.0)
    assert facing_pose((3.2, 3.65, 0.0), Spot("B", (1.6, 0.65)))[2] < -90.0


def test_facing_pose_without_start_keeps_yaw_zero():
    assert facing_pose(None, Spot("A", (1.0, 2.0))) == (1.0, 2.0, 0.0)


def test_after_arrival_georg_turns_to_what_is_at_the_place():
    spot = Spot("Esstisch", (0.55, 2.65), look_at=(1.7, 2.65))
    assert math.isclose(turn_to_look_at((0.55, 2.65, 90.0), spot), -math.pi / 2)
    assert math.isclose(turn_to_look_at((0.55, 2.65, -170.0), spot), math.radians(170.0))
    assert turn_to_look_at((0.55, 2.65, 90.0), Spot("Mitte", (3.2, 3.65))) == 0.0


def test_confirm_request_carries_the_goal_in_map():
    request = confirm_request("agent", "drive to Sofa", (1.7, 6.1, 90.0))
    assert (request.requester, request.description) == ("agent", "drive to Sofa")
    assert request.goal.header.frame_id == "map"
    assert request.goal.pose.position.x == 1.7
    assert math.isclose(request.goal.pose.orientation.z, math.sin(math.pi / 4))


def test_seen_objects_from_an_array_or_a_list():
    array = Detection3DArray(detections=[_detection("bottle", 1.3, 2.65), Detection3D()])
    assert seen_objects(array) == [SeenObject("bottle", 1.3, 2.65)]
    assert seen_objects([_detection("mug", 2.0, 2.4)]) == [SeenObject("mug", 2.0, 2.4)]
