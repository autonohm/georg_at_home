"""Tests for places of a world and the goal at a place (no ROS)."""

import math

from task_manager.core_places import (
    furniture_centres,
    landmarks,
    nearest_place,
    place_goal,
    places_from_world,
)

PLACES = {"Eingang": (1.6, 0.65), "Esstisch": (0.55, 2.65)}


def test_places_from_world_keeps_only_places():
    world = {"objects": {"Sofa": {"type": "place", "position": [1, 2]}, "S": {"type": "sim_start"}}}
    assert places_from_world(world) == {"Sofa": (1.0, 2.0)}
    world["polygons"] = [{"name": "Sofa", "points": [[0, 0], [2, 0], [2, 1], [0, 1]]}]
    assert furniture_centres(world, {"Sofa": (1.0, 2.0)}) == {"Sofa": (1.0, 0.5)}


def test_objects_are_named_by_the_furniture_they_lie_on():
    places = {"Esstisch": (0.55, 2.65), "Person_Kueche": (2.85, 2.1)}
    table = {"Esstisch": (1.7, 2.65)}
    assert nearest_place(places, 2.04, 2.45) == "Person_Kueche"
    assert nearest_place(landmarks(places, table), 2.04, 2.45) == "Esstisch"
    assert nearest_place(PLACES, 0.5, 2.5) == "Esstisch"


def test_goal_faces_along_the_way():
    assert place_goal((0.0, 0.0, 90.0), (1.0, 1.0), None) == ((1.0, 1.0, 45.0), 0.0)
    assert place_goal((3.2, 3.65, 0.0), (1.6, 0.65), None)[0][2] < -90.0


def test_goal_without_start_keeps_yaw_zero():
    assert place_goal(None, (1.0, 2.0), None) == ((1.0, 2.0, 0.0), 0.0)


def test_after_arrival_georg_turns_to_the_furniture():
    _, turn = place_goal((0.55, 0.0, 0.0), (0.55, 2.65), (1.7, 2.65))
    assert math.isclose(turn, -math.pi / 2)
    _, turn = place_goal((5.0, 2.65, 0.0), (0.55, 2.65), (-1.0, 2.65))
    assert turn == 0.0  # float rest of 1e-16 would start a Nav2 spin


def test_tiny_turns_are_skipped():
    _, turn = place_goal(None, (0.0, 0.0), (1.0, 0.04))
    assert turn == 0.0
    _, turn = place_goal(None, (0.0, 0.0), (1.0, 0.06))
    assert turn > 0.05
