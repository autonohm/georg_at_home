"""Render a one-Gaussian scene: colour and depth in front of the camera, black elsewhere."""

import math

import numpy as np
import pytest

SH_C0 = 0.28209479  # zeroth spherical-harmonics coefficient of 3DGS colours
LOOK_ALONG_X = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], dtype=float)  # optical axes


def _red_blob(path: str, height_m: float = 1.3, heights: tuple = ()) -> None:
    plyfile = pytest.importorskip("plyfile")
    fields = ["x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", "opacity"]
    fields += ["scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    dc = 0.5 / SH_C0
    log_scale = math.log(0.3)
    rows = [
        (2.0, 0.0, z, dc, -dc, -dc, 10.0, log_scale, log_scale, log_scale, 1.0, 0, 0, 0)
        for z in heights or (height_m,)
    ]
    vertex = np.array(rows, dtype=[(f, "f4") for f in fields])
    plyfile.PlyData([plyfile.PlyElement.describe(vertex, "vertex")]).write(path)


def test_blob_ahead_is_red_at_its_distance_and_the_rest_is_empty(tmp_path):
    torch = pytest.importorskip("torch")
    splat = pytest.importorskip("sim_cameras.splat")  # needs the splat image (gsplat)
    if not torch.cuda.is_available():
        pytest.skip("needs a CUDA GPU")
    _red_blob(str(tmp_path / "blob.ply"))
    scene = splat.SplatScene(str(tmp_path / "blob.ply"), (64, 48), 45.0)
    rgb, depth = scene.render(np.array([0.0, 0.0, 1.3]), LOOK_ALONG_X, with_depth=True)
    scene.close()
    assert rgb.shape == (48, 64, 3) and rgb.dtype == np.uint8
    assert rgb[24, 32, 0] > 200 and rgb[24, 32, 1] < 60
    assert depth[24, 32] == pytest.approx(2.0, abs=0.3)
    assert rgb[0, 0].max() < 10 and depth[0, 0] < 0.1


def test_floor_height_shifts_the_camera_into_the_splat_frame(tmp_path):
    torch = pytest.importorskip("torch")
    splat = pytest.importorskip("sim_cameras.splat")
    if not torch.cuda.is_available():
        pytest.skip("needs a CUDA GPU")
    _red_blob(str(tmp_path / "low.ply"), height_m=0.8)  # splat floor at -0.5, blob 1.3 above it
    scene = splat.SplatScene(str(tmp_path / "low.ply"), (64, 48), 45.0, floor_z=-0.5)
    rgb, _ = scene.render(np.array([0.0, 0.0, 1.3]), LOOK_ALONG_X, with_depth=False)
    scene.close()
    assert rgb[24, 32, 0] > 200 and rgb[24, 32, 1] < 60


def test_an_object_of_the_splat_moves_with_its_pose(tmp_path):
    torch = pytest.importorskip("torch")
    splat = pytest.importorskip("sim_cameras.splat")
    if not torch.cuda.is_available():
        pytest.skip("needs a CUDA GPU")
    from sim_worlds.scene_object import SceneObject  # pylint: disable=import-outside-toplevel

    _red_blob(str(tmp_path / "blob.ply"))
    scene = splat.SplatScene(str(tmp_path / "blob.ply"), (64, 48), 45.0)
    ball = SceneObject("ball_1", "sports_ball", 2.0, 0.0, 1.3, (0.6, 0.6, 0.6))
    other = SceneObject("cup_1", "cup", 5.0, 5.0, 0.05, (0.1, 0.1, 0.1))  # not in the splat
    scene.cut_objects([ball, other], {})  # where the recording has them
    assert scene.set_objects([ball, other]) == {"ball_1"}
    assert scene.set_objects([SceneObject("ball_1", "sports_ball", 2.0, 3.0, 1.3, ball.size)])
    rgb, _ = scene.render(np.array([0.0, 0.0, 1.3]), LOOK_ALONG_X, with_depth=False)
    scene.close()
    assert rgb[24, 32].max() < 10  # it rolled out of view


def test_flowers_in_the_cut_box_move_with_their_vase(tmp_path):
    torch = pytest.importorskip("torch")
    splat = pytest.importorskip("sim_cameras.splat")
    if not torch.cuda.is_available():
        pytest.skip("needs a CUDA GPU")
    from sim_worlds.scene_object import SceneObject  # pylint: disable=import-outside-toplevel

    _red_blob(str(tmp_path / "vase.ply"), heights=(0.5, 1.3))  # vase low, flowers at eye height
    scene = splat.SplatScene(str(tmp_path / "vase.ply"), (64, 48), 45.0)
    vase = SceneObject("vase_1", "vase", 2.0, 0.0, 0.5, (0.4, 0.4, 0.4))
    scene.cut_objects([vase], {"vase_1": (np.array([1.7, -0.3, 0.3]), np.array([2.3, 0.3, 1.7]))})
    scene.set_objects([SceneObject("vase_1", "vase", 2.0, 3.0, 0.5, vase.size)])
    rgb, _ = scene.render(np.array([0.0, 0.0, 1.3]), LOOK_ALONG_X, with_depth=False)
    scene.close()
    assert rgb[24, 32].max() < 10  # the flowers went with the vase
