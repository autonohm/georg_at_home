from importlib import import_module

import numpy as np
import pytest

import mujoco

TABLE = ((0.0, -0.25, 0.0), (0.5, 0.25, 0.4))
CUP = ((0.43, -0.05, 0.4), (0.63, 0.05, 0.6))  # stands over the table edge, so it falls


def world_mjcf(*args):
    # skipped here, not for the module: a module-level skip hides every test of the folder
    pytest.importorskip("pxr")  # usd-core: sim_worlds image
    return import_module("sim_worlds.sage_world").world_mjcf(*args)


def _corners(lo, hi):
    return [
        {"x": x, "y": y, "z": z}
        for x in (lo[0], hi[0])
        for y in (lo[1], hi[1])
        for z in (lo[2], hi[2])
    ]


def _usda(path, boxes):
    """One mesh prim holding several boxes, like a SAGE hull with an object baked in."""
    points, counts, indices = [], [], []
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    for lo, hi in boxes:
        base = len(points)
        points += [
            (x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])
        ]
        for quad in quads:
            counts.append(4)
            indices += [base + i for i in quad]
    path.write_text(
        '#usda 1.0\n(\n    upAxis = "Z"\n    metersPerUnit = 1\n)\n'
        'def Xform "Root"\n{\n    def Mesh "TableWithCup"\n    {\n'
        f"        int[] faceVertexCounts = {counts}\n"
        f"        int[] faceVertexIndices = {indices}\n"
        f"        point3f[] points = {[tuple(map(float, p)) for p in points]}\n"
        "    }\n}\n",
        encoding="utf-8",
    )
    return str(path)


@pytest.fixture(name="model")
def model_fixture(tmp_path):
    usd = _usda(tmp_path / "collision.usda", [TABLE, CUP])
    labels = [
        {"ins_id": "1", "label": "table", "bounding_box": _corners(*TABLE)},
        {"ins_id": "2", "label": "cup", "bounding_box": _corners(*CUP)},
    ]
    objects = {
        "cup_1": {"category": "cup", "position": [0.53, 0.0, 0.5], "dimensions_m": [0.2, 0.1, 0.2]}
    }
    return mujoco.MjModel.from_xml_string(
        world_mjcf(usd, {"walls": []}, labels, objects, {"cup": 0.3})
    )


def test_furniture_is_static_and_the_object_a_free_body(model):
    assert model.njnt == 1 and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE
    cup = model.body("cup_1")
    assert model.body_mass[cup.id] == pytest.approx(0.3)
    static = [
        g
        for g in range(model.ngeom)
        if model.geom_bodyid[g] == 0 and model.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH
    ]
    assert len(static) == 1


def test_the_free_object_falls_to_the_floor_and_tips_over(model):
    data = mujoco.MjData(model)
    mujoco.mj_step(model, data, nstep=int(1.0 / model.opt.timestep))
    cup = model.body("cup_1").id
    assert data.xpos[cup][2] < 0.15  # bottom started at 0.4 m
    assert not np.allclose(np.abs(data.xquat[cup]), [1, 0, 0, 0], atol=0.05)
    assert not np.isnan(data.qpos).any()


def test_an_object_without_pieces_becomes_a_box_of_its_size(tmp_path):
    usd = _usda(tmp_path / "collision.usda", [TABLE])
    labels = [{"ins_id": "1", "label": "table", "bounding_box": _corners(*TABLE)}]
    objects = {
        "apple_1": {
            "category": "apple",
            "position": [0.2, 0.0, 0.44],
            "dimensions_m": [0.08, 0.08, 0.08],
        }
    }
    model = mujoco.MjModel.from_xml_string(
        world_mjcf(usd, {"walls": []}, labels, objects, {"apple": 0.2})
    )
    apple = model.body("apple_1").id
    assert model.body_mass[apple] == pytest.approx(0.2)
    geom = model.body_geomadr[apple]
    assert model.geom_type[geom] == mujoco.mjtGeom.mjGEOM_BOX
    assert model.geom_size[geom] == pytest.approx([0.04, 0.04, 0.04])


def test_objects_in_a_bowl_stay_in_it(tmp_path):
    bowl_box = ((0.1, -0.1, 0.4), (0.3, 0.1, 0.48))  # its hull is solid, the apple lies inside
    usd = _usda(tmp_path / "collision.usda", [TABLE, bowl_box])
    labels = [
        {"ins_id": "1", "label": "table", "bounding_box": _corners(*TABLE)},
        {"ins_id": "2", "label": "bowl", "bounding_box": _corners(*bowl_box)},
    ]
    bowl = {"category": "bowl", "position": [0.2, 0.0, 0.44], "dimensions_m": [0.2, 0.2, 0.08]}
    apple = {
        "category": "apple",
        "position": [0.23, 0.02, 0.44],
        "dimensions_m": [0.06, 0.06, 0.06],
    }
    masses = {"bowl": 0.3, "apple": 0.2}
    xml = world_mjcf(usd, {"walls": []}, labels, {"bowl_1": bowl, "apple_1": apple}, masses)
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    mujoco.mj_step(model, data, nstep=500)
    foot = data.xpos[model.body("apple_1").id]
    assert foot == pytest.approx([0.23, 0.02, 0.41], abs=0.03)  # not pushed out of the bowl


def test_a_tray_under_a_cup_stays_with_the_table(tmp_path):
    tray = ((0.15, -0.15, 0.4), (0.49, 0.15, 0.42))  # centre beside the cup
    cup = ((0.2, -0.05, 0.4), (0.3, 0.05, 0.5))
    usd = _usda(tmp_path / "collision.usda", [TABLE, tray, cup])
    labels = [
        {"ins_id": "1", "label": "table", "bounding_box": _corners(*TABLE)},
        {"ins_id": "2", "label": "tray", "bounding_box": _corners(*tray)},
        {"ins_id": "3", "label": "cup", "bounding_box": _corners(*cup)},
    ]
    objects = {
        "cup_1": {"category": "cup", "position": [0.25, 0.0, 0.45], "dimensions_m": [0.1, 0.1, 0.1]}
    }
    model = mujoco.MjModel.from_xml_string(
        world_mjcf(usd, {"walls": []}, labels, objects, {"cup": 0.3})
    )
    assert model.body_geomnum[model.body("cup_1").id] == 1  # the cup's own piece, not the tray
