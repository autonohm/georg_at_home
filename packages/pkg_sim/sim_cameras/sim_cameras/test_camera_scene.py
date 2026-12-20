"""Check the head camera optical axis and compilation of the lit arena."""

from pathlib import Path

import numpy as np
import pytest
from sim_engine_mujoco.mjcf import build_mjcf

from sim_cameras.camera_scene import (
    add_meshes,
    add_visuals,
    depth_mm,
    free_camera,
    intrinsics,
    is_full_model,
    optical_pose,
    rotation_matrix,
)
from sim_worlds.world import World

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


def test_full_models_are_told_apart_from_snippets(tmp_path):
    full, snippet = tmp_path / "scene.xml", tmp_path / "snippet.xml"
    full.write_text('<?xml version="1.0"?>\n<!-- house -->\n<mujoco model="h"/>', encoding="utf-8")
    snippet.write_text("<mujocoinclude><asset/></mujocoinclude>", encoding="utf-8")
    assert is_full_model(str(full))
    assert not is_full_model(str(snippet))


def test_intrinsics_have_square_pixels_and_centred_principal_point():
    fx, fy, cx, cy = intrinsics(640, 360, np.radians(90.0))
    assert fx == pytest.approx(320.0) and fy == pytest.approx(320.0)
    assert (cx, cy) == (320.0, 180.0)


def test_depth_in_millimetres_with_zero_outside_the_range():
    depth = depth_mm(np.array([[0.1, 1.2345], [7.0, np.inf]]), min_m=0.2, max_m=6.0)
    assert depth.dtype == np.uint16
    assert depth.tolist() == [[0, 1234], [0, 0]]


def test_optical_pose_puts_the_mount_on_the_turned_base():
    base_rot = rotation_matrix(0, 0, 0.5**0.5, 0.5**0.5)  # base yawed 90 deg
    looking_forward = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]])  # REP 103 optical axes
    position, rotation = optical_pose(
        np.array([1.0, 2.0, 0.0]), base_rot, np.array([0.1, 0.0, 1.3]), looking_forward
    )
    assert position == pytest.approx([1.0, 2.1, 1.3])
    assert rotation[:, 2] == pytest.approx([0, 1, 0])  # optical z: world +y
    assert rotation[:, 1] == pytest.approx([0, 0, -1])  # optical y: down
