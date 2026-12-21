import math

import numpy as np
import pytest
import yaml

from sim_worlds import interiorgs
from sim_worlds.interiorgs_rooms import items
from sim_worlds.map_yaml import dump_map
from sim_worlds.world import World, _dist_point_segment, _edges

ROOM = [(0.0, 0.0), (6.0, 0.0), (6.0, 4.0), (0.0, 4.0)]


def _label(name: str, rect: tuple, z=(0.0, 0.8)) -> dict:
    x0, y0, x1, y1 = rect
    corners = [(x, y, z_) for x in (x0, x1) for y in (y0, y1) for z_ in z]
    return {"label": name, "bounding_box": [{"x": x, "y": y, "z": z_} for x, y, z_ in corners]}


def _distance(point, polygon) -> float:
    return min(_dist_point_segment(point, e) for e in _edges(polygon))


def test_scene_objects_keep_graspable_things_with_position_and_size():
    labels = [_label("cup", (1.0, 2.0, 1.1, 2.1), (0.75, 0.85)), _label("chair", (2, 2, 2.5, 2.5))]
    objects = interiorgs.scene_objects(items(labels))
    assert list(objects) == ["cup_1"]
    assert objects["cup_1"]["category"] == "cup"
    assert objects["cup_1"]["position"] == pytest.approx([1.05, 2.05, 0.8])
    assert objects["cup_1"]["dimensions_m"] == pytest.approx([0.1, 0.1, 0.1])


def test_flowers_standing_in_a_vase_widen_its_cut_box():
    vase = _label("vase", (1.0, 2.0, 1.2, 2.2), (0.45, 0.7))
    flowers = _label("plant", (0.9, 1.9, 1.3, 2.3), (0.46, 1.0))  # stands at the vase's foot
    table = _label("table", (0.5, 1.5, 1.5, 2.5), (0.0, 0.45))
    objects = interiorgs.scene_objects(items([vase, flowers, table]))
    assert objects["vase_1"]["dimensions_m"] == pytest.approx([0.2, 0.2, 0.25])  # the vase alone
    assert np.ravel(objects["vase_1"]["cut_box_m"]) == pytest.approx(
        [0.9, 1.9, 0.45, 1.3, 2.3, 1.0]
    )


def test_a_shelf_or_a_bowl_does_not_join_what_stands_in_it():
    apple = _label("apple", (1.0, 2.0, 1.1, 2.1), (0.46, 0.54))
    bowl = _label("bowl", (0.9, 1.9, 1.2, 2.2), (0.45, 0.6))  # an object of its own
    shelf = _label("cabinet", (0.0, 1.0, 2.0, 3.0), (0.45, 2.0))  # same foot, much higher
    objects = interiorgs.scene_objects(items([apple, bowl, shelf]))
    assert "cut_box_m" not in objects["apple_1"]


def test_a_tray_under_a_cup_stays_apart():
    cup = _label("cup", (1.0, 2.0, 1.1, 2.1), (0.46, 0.56))
    tray = _label("tray", (0.8, 1.8, 1.4, 2.4), (0.45, 0.48))  # same foot, but lower than the cup
    assert "cut_box_m" not in interiorgs.scene_objects(items([cup, tray]))["cup_1"]


def test_world_doc_has_rooms_places_furniture_objects_and_the_splat(tmp_path):
    occupancy = np.full((40, 60), 255, dtype=np.uint8)
    occupancy[[0, -1], :] = 0
    occupancy[:, [0, -1]] = 0
    occupancy[15:25, 10:20] = 0  # dining table: the dataset's occupancy holds the furniture
    meta = {"scale": 0.1, "upper": [6.0, 4.0, 1.0], "lower": [0.0, 0.0, 0.1]}
    structure = {
        "rooms": [{"profile": [[0.1, 0.1], [5.9, 0.1], [5.9, 3.9], [0.1, 3.9]]}],
        "holes": [],
    }
    labels = [
        _label("Multi person sofa", (0.5, 1.5, 1.3, 2.5)),
        _label("dining table", (4.0, 1.5, 5.0, 2.5)),
        _label("cup", (4.4, 1.9, 4.5, 2.0), (0.75, 0.85)),
    ]
    doc = interiorgs.world_doc(structure, labels, occupancy, meta, "/root/interiorgs/x/3dgs.ply")
    assert set(doc["rooms"]) == {"LivingRoom", "DiningRoom"}
    kinds = {name: entry["type"] for name, entry in doc["objects"].items()}
    assert kinds["LivingRoom"] == kinds["DiningRoom"] == kinds["DiningRoom_DiningTable"] == "place"
    assert kinds["Start"] == "sim_start"
    assert {"name": "DiningRoom_DiningTable", "type": "furniture", "top_z_m": 0.8}.items() <= next(
        p for p in doc["polygons"] if p["name"] == "DiningRoom_DiningTable"
    ).items()
    assert doc["scene_objects"]["cup_1"]["category"] == "cup"
    assert doc["camera_splat"] == "/root/interiorgs/x/3dgs.ply"
    assert doc["camera_splat_floor_z"] == 0.0
    path = tmp_path / "world.yaml"
    path.write_text(dump_map(doc), encoding="utf-8")
    world = World.from_yaml(str(path))
    assert not world.is_free((4.5, 2.0))  # the table blocks
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["rooms"]["LivingRoom"][0] == [0.1, 0.1]
    assert all(math.isfinite(v) for v in doc["objects"]["LivingRoom"]["position"])
