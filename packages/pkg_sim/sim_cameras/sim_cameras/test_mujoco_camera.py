"""Render the MuJoCo camera scene of a map: colour and metric depth inside the world."""

from pathlib import Path

import numpy as np
import pytest

MAPS = Path(__file__).resolve().parents[3] / "pkg_slam" / "maps"
LOOK_ALONG_X = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], dtype=float)  # optical axes


def test_view_into_the_room_has_colour_and_depth_within_the_map():
    camera = pytest.importorskip("sim_cameras.mujoco_camera")  # needs mujoco
    scene = camera.MujocoScene(str(MAPS / "Nav_Test.yaml"), "", (64, 48), 45.0)
    rgb, depth = scene.render(np.array([3.0, 0.0, 0.25]), LOOK_ALONG_X, with_depth=True)
    scene.close()
    assert rgb.shape == (48, 64, 3) and rgb.std() > 0
    assert depth.shape == (48, 64)
    assert 0.1 < depth[24, 32] < 12.0  # a 0.5 m high wall of the 10 m x 9.5 m map


def test_without_depth_only_colour_is_rendered():
    camera = pytest.importorskip("sim_cameras.mujoco_camera")
    scene = camera.MujocoScene(str(MAPS / "Nav_Test.yaml"), "", (32, 24), 45.0)
    _, depth = scene.render(np.array([3.0, 0.0, 0.25]), LOOK_ALONG_X, with_depth=False)
    scene.close()
    assert depth is None
