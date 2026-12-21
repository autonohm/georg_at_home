import json

import numpy as np
import pytest
import yaml
from PIL import Image

from sim_worlds import interiorgs_world


def _label(name: str, x0: float, y0: float, x1: float, y1: float) -> dict:
    corners = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0.0, 0.8)]
    box = [{"x": x, "y": y, "z": z} for x, y, z in corners]
    return {"ins_id": name, "label": name, "bounding_box": box}


def _scene(data, scene: str) -> None:
    """A 6 x 4 m apartment with a sofa and a dining table, as the datasets store it."""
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
        json.dumps({"rooms": [{"profile": room}], "holes": [], "walls": []}), encoding="utf-8"
    )
    (folder / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    (folder / "splat.ply").write_bytes(b"")
    (folder / "collision.usd").write_text(
        '#usda 1.0\ndef Xform "Root"\n{\n    def Mesh "Sofa"\n    {\n'
        "        int[] faceVertexCounts = [3, 3, 3, 3]\n"
        "        int[] faceVertexIndices = [0, 1, 2, 0, 1, 3, 0, 2, 3, 1, 2, 3]\n"
        "        point3f[] points = [(0.5, 1.5, 0), (1.3, 1.5, 0), (0.5, 2.5, 0), (0.5, 1.5, 0.8)]\n"
        "    }\n}\n",
        encoding="utf-8",
    )


def test_prepare_builds_the_map_and_the_check_image_of_a_fetched_scene(tmp_path):
    pytest.importorskip("pxr")  # usd-core: sim_worlds image
    _scene(tmp_path / "data", "0001_1")
    out = interiorgs_world.prepare(
        tmp_path / "data", tmp_path / "maps", "interiorgs/0001_1.yaml", None, "/root/worlds"
    )
    assert out == tmp_path / "maps" / "interiorgs" / "0001_1.yaml"
    doc = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert set(doc["rooms"]) == {"LivingRoom", "DiningRoom"}
    assert doc["camera_splat"] == "/root/worlds/0001_1/splat.ply"
    assert Image.open(out.with_name("0001_1_rooms.png")).size[0] > 100


def test_prepare_builds_the_physics_world_from_the_sage_collision_mesh(tmp_path):
    pytest.importorskip("pxr")  # usd-core: sim_worlds image
    _scene(tmp_path / "data", "0001_1")
    out = interiorgs_world.prepare(
        tmp_path / "data", tmp_path / "maps", "interiorgs/0001_1.yaml", None, "/root/worlds"
    )
    doc = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert doc["physics_mjcf"] == "/root/worlds/0001_1/physics.xml"
    physics = (tmp_path / "data" / "0001_1" / "physics.xml").read_text(encoding="utf-8")
    assert physics.count("<mesh ") == 1


def test_prepare_leaves_other_maps_alone(tmp_path):
    assert (
        interiorgs_world.prepare(tmp_path, tmp_path, "Arena.yaml", None, "/root/interiorgs") is None
    )
    assert not list(tmp_path.iterdir())


def test_fetch_without_token_stops_with_a_hint_when_files_are_missing(tmp_path):
    with pytest.raises(SystemExit, match="HF_TOKEN"):
        interiorgs_world.fetch(tmp_path, "0001_1", None)


def test_fetch_stores_the_dataset_splat_as_splat_ply_and_skips_files_that_are_there(
    tmp_path, monkeypatch
):
    downloaded = []

    def fake_download(_repo, filename, local_dir, **_kwargs):
        downloaded.append(filename)
        path = local_dir / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
        return str(path)

    monkeypatch.setattr(interiorgs_world, "hf_hub_download", fake_download)
    interiorgs_world.fetch(tmp_path, "0001_1", "token")
    assert (tmp_path / "0001_1" / "splat.ply").exists()
    assert not (tmp_path / "0001_1" / "3dgs_compressed.ply").exists()
    downloaded.clear()
    interiorgs_world.fetch(tmp_path, "0001_1", "token")
    assert not downloaded
