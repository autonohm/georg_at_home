"""Check the head camera optical axis and compilation of the lit arena."""

from pathlib import Path

import numpy as np
import pytest

from georg_sim.camera_scene import add_meshes, add_visuals, free_camera, rotation_matrix
from georg_sim.mjcf import build_mjcf
from georg_sim.world import World

MAPS = Path(__file__).resolve().parents[3] / "pkg_slam" / "maps"


def test_compiled_camera_scene_contains_furniture_and_hides_box_walls():
    mujoco = pytest.importorskip("mujoco")
    world = World.from_yaml(MAPS / "Arena.yaml")
    xml = add_meshes(add_visuals(build_mjcf(world)), str(MAPS / "Arena_visuals.xml"))
    model = mujoco.MjModel.from_xml_string(xml)
    assert model.nmesh > 0
    assert model.geom("wall0").rgba[3] == 0


def test_free_camera_looks_along_rotated_optical_axis():
    rotation = rotation_matrix(0, 0.5**0.5, 0, 0.5**0.5)
    lookat, distance, azimuth, elevation = free_camera(np.array([1.0, 2.0, 3.0]), rotation[:, 2])
    assert lookat == pytest.approx((2, 2, 3))
    assert (distance, azimuth, elevation) == pytest.approx((1, 0, 0), abs=1e-8)
