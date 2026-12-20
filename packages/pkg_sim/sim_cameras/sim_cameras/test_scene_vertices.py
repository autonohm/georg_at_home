import numpy as np
import pytest

import mujoco
from sim_cameras.scene_vertices import vertex_sets

SCENE = """<mujoco><worldbody>
  <geom name="table_leg" type="box" pos="1 2 0.35" size="0.02 0.02 0.35"/>
  <geom name="ball" type="sphere" pos="0 0 1" size="0.1"/>
  <geom name="floor" type="plane" size="5 5 0.1"/>
</worldbody></mujoco>"""


@pytest.fixture(name="scene")
def scene_fixture():
    model = mujoco.MjModel.from_xml_string(SCENE)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def test_box_and_sphere_geoms_give_world_vertices(scene):
    model, data = scene
    sets = vertex_sets(model, data, [0, 1])
    leg, ball = sets[0], sets[1]
    assert leg[:, 0].min() == pytest.approx(0.98) and leg[:, 2].max() == pytest.approx(0.7)
    assert np.ptp(ball[:, 2]) == pytest.approx(0.2)


def test_planes_have_no_footprint(scene):
    model, data = scene
    assert not vertex_sets(model, data, [2])
