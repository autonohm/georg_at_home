import random

import pytest

from georg_sim import molmo
from georg_sim.world import World


def test_snake_case_of_thor_categories():
    assert molmo.snake_case("DishSponge") == "dish_sponge"
    assert molmo.snake_case("TVStand") == "tv_stand"
    assert molmo.snake_case("Cup") == "cup"


def test_scene_objects_list_movable_objects_with_numbered_names():
    metadata = {
        "objects": {
            "cup_b": {"category": "Cup", "is_static": False},
            "cup_a": {"category": "Cup", "is_static": False},
            "sofa_x": {"category": "Sofa", "is_static": True},
            "mug_lost": {"category": "Mug", "is_static": False},
        }
    }
    boxes = {
        "cup_a": ((1.0, 2.0, 0.8), (0.08, 0.08, 0.1)),
        "cup_b": ((3.0, 1.0, 0.9), (0.1, 0.1, 0.1)),
    }
    objects = molmo.scene_objects(metadata, boxes)
    assert list(objects) == ["cup_1", "cup_2"]  # sorted by body; the unrendered mug is left out
    assert objects["cup_1"] == {
        "category": "cup",
        "body": "cup_a",
        "frame": "map",
        "position": [1.0, 2.0, 0.8],
        "dimensions_m": [0.08, 0.08, 0.1],
    }


def test_room_places_are_free_points_named_after_the_room_type():
    walls = [(0.0, 0.0), (6.0, 0.0), (6.0, 4.0), (0.0, 4.0)]
    table = [(1.5, 1.5), (2.5, 1.5), (2.5, 2.5), (1.5, 2.5)]  # blocks the kitchen centre
    world = World(walls, [table], [], {})
    rooms = [
        {
            "roomType": "Kitchen",
            "floorPolygon": [
                {"x": 0, "z": 0},
                {"x": 4, "z": 0},
                {"x": 4, "z": 4},
                {"x": 0, "z": 4},
            ],
        },
        {
            "roomType": "Bedroom",
            "floorPolygon": [
                {"x": 4, "z": 0},
                {"x": 6, "z": 0},
                {"x": 6, "z": 2},
                {"x": 4, "z": 2},
            ],
        },
        {
            "roomType": "Bedroom",
            "floorPolygon": [
                {"x": 4, "z": 2},
                {"x": 6, "z": 2},
                {"x": 6, "z": 4},
                {"x": 4, "z": 4},
            ],
        },
    ]
    places = molmo.room_places(rooms, world, clearance_m=0.4)
    assert list(places) == ["Kitchen", "Bedroom", "Bedroom_2"]
    for x, y in places.values():
        assert world.is_free((x, y), 0.4)
    assert places["Bedroom"] == pytest.approx((5.0, 1.0), abs=0.11)


def test_random_lights_are_repeatable_and_inside_the_rooms():
    rooms = [
        [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)],
        [(4.0, 0.0), (8.0, 0.0), (8.0, 4.0), (4.0, 4.0)],
    ]
    first = molmo.random_lights(random.Random(3), rooms, height_m=2.2)
    assert first == molmo.random_lights(random.Random(3), rooms, height_m=2.2)
    assert first != molmo.random_lights(random.Random(4), rooms, height_m=2.2)
    assert len(first) == 2
    assert 0.0 < first[0].pos[0] < 4.0 and 4.0 < first[1].pos[0] < 8.0
    assert all(0.0 < c <= 1.0 for light in first for c in light.diffuse)


def test_tint_keeps_alpha_and_stays_in_range():
    rgba = molmo.tint((0.95, 0.5, 0.1, 0.7), random.Random(1), spread=0.2)
    assert rgba[3] == 0.7
    assert all(0.0 <= c <= 1.0 for c in rgba)


def test_world_yaml_has_map_places_start_and_obstacles():
    data = molmo.world_yaml(
        polygons=[[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]],
        places={"Kitchen": (0.5, 0.2)},
        start="Kitchen",
        scene_objects={},
        camera_scene="/root/molmo/x.xml",
    )
    assert data["camera_scene"] == "/root/molmo/x.xml"
    assert data["objects"]["Kitchen"] == {"type": "place", "frame": "map", "position": [0.5, 0.2]}
    assert data["objects"]["Start"]["type"] == "sim_start"
    assert data["polygons"][0]["type"] == "obstacle"
    assert data["map"]["origin"] == [-0.3, -0.3]
