import pytest
import yaml

from sim_worlds.map_yaml import dump_map, room_places, world_yaml
from sim_worlds.world import World


def test_dump_map_writes_each_point_list_on_one_line():
    doc = {
        "map": {"resolution": 0.05, "origin": [-0.3, -0.3]},
        "polygons": [{"name": "Hindernis_0", "points": [[0.0, 0.0], [1.5, 0.0], [1.5, 2.0]]}],
    }
    text = dump_map(doc)
    assert "  origin: [-0.3, -0.3]\n" in text
    assert "  points: [[0.0, 0.0], [1.5, 0.0], [1.5, 2.0]]\n" in text
    assert yaml.safe_load(text) == doc


def test_dump_map_keeps_key_order_and_mappings_in_block_style():
    doc = {"objects": {"Start": {"type": "sim_start", "position": [1.0, 2.0]}}, "camera_scene": "x"}
    assert dump_map(doc) == (
        "objects:\n  Start:\n    type: sim_start\n    position: [1.0, 2.0]\ncamera_scene: x\n"
    )


def test_dump_map_does_not_wrap_long_point_lists():
    points = [[float(i), float(i)] for i in range(100)]
    text = dump_map({"points": points})
    assert len(text.splitlines()) == 1
    assert yaml.safe_load(text) == {"points": points}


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
    places = room_places(rooms, world, clearance_m=0.4)
    assert list(places) == ["Kitchen", "Bedroom", "Bedroom_2"]
    for x, y in places.values():
        assert world.is_free((x, y), 0.4)
    assert places["Bedroom"] == pytest.approx((5.0, 1.0), abs=0.11)


def test_world_yaml_has_map_places_start_and_obstacles():
    data = world_yaml(
        polygons=[[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]],
        places={"Kitchen": (0.5, 0.2)},
        start="Kitchen",
        scene_objects={},
        source="pkg_sim test",
    )
    assert list(data) == ["map", "objects", "scene_objects", "polygons"]
    assert data["map"]["source"] == "pkg_sim test"
    assert data["objects"]["Kitchen"] == {"type": "place", "frame": "map", "position": [0.5, 0.2]}
    assert data["objects"]["Start"]["type"] == "sim_start"
    assert data["polygons"][0]["type"] == "obstacle"
    assert data["map"]["origin"] == [-0.3, -0.3]
