import math

import pytest

import mujoco
from sim_engine_mujoco.loose_objects import LooseObjects
from sim_engine_mujoco.objects import Furniture, ObjectRequest
from sim_worlds.mjcf import OBJECT_COLLISION, scene_mjcf
from sim_worlds.scene_object import SceneObject

TABLE = '<geom type="box" pos="3 0 0.2" size="0.3 0.3 0.2"/>'
BOOK = '<geom type="box" pos="3.22 0 0.425" size="0.06 0.06 0.025"/>'  # static, on the table
VASE_BODY = (
    '<body name="vase_1" pos="3 0 0.4"><freejoint name="vase_1"/>'
    f'<geom type="box" pos="0 0 0.1" size="0.05 0.05 0.1" mass="0.8" {OBJECT_COLLISION}/></body>'
)
VASE = SceneObject("vase_1", "vase", 3.0, 0.0, 0.5, (0.1, 0.1, 0.2))
CUP = SceneObject("cup_1", "cup", 1.0, 1.0, 0.05, (0.08, 0.08, 0.1))
TOPS = {"table": Furniture([(2.7, -0.3), (3.3, -0.3), (3.3, 0.3), (2.7, 0.3)], 0.4)}


@pytest.fixture(name="world")
def world_fixture():
    model = mujoco.MjModel.from_xml_string(scene_mjcf(TABLE + BOOK, VASE_BODY))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data, LooseObjects([VASE, CUP], TOPS, model, data)


def test_bodies_report_their_simulated_pose_others_their_map_pose(world):
    model, data, objects = world
    vase, cup = objects.current()
    assert (vase.x, vase.y, vase.z) == pytest.approx((3.0, 0.0, 0.5))
    assert cup == CUP
    tipped = model.joint("vase_1").qposadr[0]
    data.qpos[tipped + 3 : tipped + 7] = (math.cos(math.pi / 4), math.sin(math.pi / 4), 0.0, 0.0)
    mujoco.mj_forward(model, data)
    vase, _ = objects.current()
    assert (vase.x, vase.y, vase.z) == pytest.approx((3.0, -0.1, 0.4))  # centre turned about x
    assert vase.orientation == pytest.approx((math.sin(math.pi / 4), 0, 0, math.cos(math.pi / 4)))


def test_a_body_is_moved_but_not_removed(world):
    _, data, objects = world
    data.qvel[:] = 1.0
    objects.request(ObjectRequest("vase_1", "vase", "table", 0.1, 0.0, 0.0))
    _, vase = objects.current()  # a moved object comes last
    assert (vase.x, vase.y, vase.z, *vase.orientation) == pytest.approx((3.1, 0, 0.5, 0, 0, 0, 1))
    assert not data.qvel.any()
    with pytest.raises(ValueError, match="physics"):
        objects.request(ObjectRequest("vase_1", "", "", 0.0, 0.0, 0.0))


def test_other_objects_are_put_and_removed_like_before(world):
    _, _, objects = world
    objects.request(ObjectRequest("apple_1", "apple", "", 2.0, 2.0, 0.0))
    assert [o.name for o in objects.current()] == ["vase_1", "cup_1", "apple_1"]
    objects.request(ObjectRequest("cup_1", "", "", 0.0, 0.0, 0.0))
    assert [o.name for o in objects.current()] == ["vase_1", "apple_1"]


def test_a_body_put_onto_a_static_object_stands_on_it_at_rest(world):
    model, data, objects = world
    objects.request(ObjectRequest("vase_1", "vase", "table", 0.22, 0.0, 0.0))  # onto the book
    _, vase = objects.current()
    assert vase.z == pytest.approx(0.55, abs=0.01)  # foot on the book top at 0.45
    for _ in range(250):  # 0.5 s: before the fix the contact shot it off
        mujoco.mj_step(model, data)
    _, vase = objects.current()
    assert (vase.x, vase.y, vase.z) == pytest.approx((3.22, 0.0, 0.55), abs=0.01)
