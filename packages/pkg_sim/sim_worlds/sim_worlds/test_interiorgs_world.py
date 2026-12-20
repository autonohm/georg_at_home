import json

import numpy as np
import pytest
import yaml
from PIL import Image

from sim_worlds import interiorgs_world


def _label(name: str, x0: float, y0: float, x1: float, y1: float) -> dict:
    corners = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0.0, 0.8)]
    return {"label": name, "bounding_box": [{"x": x, "y": y, "z": z} for x, y, z in corners]}


def _scene(data, scene: str) -> None:
    """A 6 x 4 m apartment with a sofa and a dining table, as the dataset stores it."""
    folder = data / scene
    folder.mkdir(parents=True)
    occupancy = np.full((40, 60), 255, dtype=np.uint8)
    occupancy[[0, -1], :] = 0
    occupancy[:, [0, -1]] = 0
    Image.fromarray(occupancy).save(folder / "occupancy.png")
    meta = {"scale": 0.1, "upper": [6.0, 4.0, 1.0], "lower": [0.0, 0.0, 0.1]}
    room = [[0.1, 0.1], [5.9, 0.1], [5.9, 3.9], [0.1, 3.9]]
    labels = [_label("sofa", 0.5, 1.5, 1.3, 2.5), _label("dining table", 4.0, 1.5, 5.0, 2.5)]
    (folder / "occupancy.json").write_text(json.dumps(meta), encoding="utf-8")
    (folder / "structure.json").write_text(
        json.dumps({"rooms": [{"profile": room}], "holes": []}), encoding="utf-8"
    )
    (folder / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    (folder / "3dgs_compressed.ply").write_bytes(b"")


def test_prepare_builds_the_map_and_the_check_image_of_a_fetched_scene(tmp_path):
    _scene(tmp_path / "data", "0001_1")
    out = interiorgs_world.prepare(
        tmp_path / "data", tmp_path / "maps", "interiorgs/0001_1.yaml", None, "/root/interiorgs"
    )
    assert out == tmp_path / "maps" / "interiorgs" / "0001_1.yaml"
    doc = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert set(doc["rooms"]) == {"LivingRoom", "DiningRoom"}
    assert doc["camera_splat"] == "/root/interiorgs/0001_1/3dgs_compressed.ply"
    assert Image.open(out.with_name("0001_1_rooms.png")).size[0] > 100


def test_prepare_leaves_other_maps_alone(tmp_path):
    assert (
        interiorgs_world.prepare(tmp_path, tmp_path, "Arena.yaml", None, "/root/interiorgs") is None
    )
    assert not list(tmp_path.iterdir())


def test_fetch_without_token_stops_with_a_hint_when_files_are_missing(tmp_path):
    with pytest.raises(SystemExit, match="HF_TOKEN"):
        interiorgs_world.fetch(tmp_path, "0001_1", None)
