"""Check that rendered objects cover the camera image only where they are nearer."""

import numpy as np
import pytest

from sim_cameras.overlay import composite
from sim_worlds.scene_object import SceneObject


def test_an_object_covers_the_scene_only_where_it_is_nearer():
    base_rgb = np.zeros((1, 3, 3), np.uint8)
    base_depth = np.array([[2.0, 0.5, 0.0]])  # wall at 2 m, table edge at 0.5 m, no splat
    over_rgb = np.full((1, 3, 3), 200, np.uint8)
    over_depth = np.array([[1.0, 1.0, 1.0]])  # the object at 1 m everywhere
    rgb, depth = composite(base_rgb, base_depth, over_rgb, over_depth)
    assert rgb[0, :, 0].tolist() == [200, 0, 200]
    assert depth[0].tolist() == [1.0, 0.5, 1.0]


def test_pixels_without_an_object_keep_the_scene():
    base_rgb = np.full((1, 2, 3), 7, np.uint8)
    base_depth = np.array([[2.0, 2.0]])
    rgb, depth = composite(base_rgb, base_depth, base_rgb * 0, np.array([[0.0, np.inf]]))
    assert rgb.tolist() == base_rgb.tolist() and depth.tolist() == base_depth.tolist()


LOOK_ALONG_X = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], dtype=float)  # optical axes
CUBE_OBJ = """v -0.1 -0.1 0
v 0.1 -0.1 0
v 0.1 0.1 0
v -0.1 0.1 0
v -0.1 -0.1 0.2
v 0.1 -0.1 0.2
v 0.1 0.1 0.2
v -0.1 0.1 0.2
vt 0 0
vt 1 1
f 1/1 3/2 2/1
f 1/1 4/2 3/2
f 5/1 6/2 7/2
f 5/1 7/2 8/1
f 1/1 2/2 6/2
f 1/1 6/2 5/1
f 2/1 3/2 7/2
f 2/1 7/2 6/1
f 3/1 4/2 8/2
f 3/1 8/2 7/1
f 4/1 1/2 5/2
f 4/1 5/2 8/1
"""


def _cube_model(folder) -> None:
    from PIL import Image  # pylint: disable=import-outside-toplevel

    folder.mkdir()
    (folder / "model.obj").write_text(CUBE_OBJ, encoding="utf-8")
    Image.new("RGB", (4, 4), (255, 0, 0)).save(folder / "texture.png")


def test_an_object_in_front_of_the_camera_is_drawn_with_its_depth(tmp_path):
    pytest.importorskip("mujoco")
    from sim_cameras.overlay import ObjectOverlay  # pylint: disable=import-outside-toplevel

    _cube_model(tmp_path / "box")
    overlay = ObjectOverlay(str(tmp_path), {"cup": "box"}, (64, 48), 45.0)
    assert overlay.render(np.zeros(3), LOOK_ALONG_X) is None  # nothing set yet
    overlay.set_objects(
        [
            SceneObject("cup_1", "cup", 1.0, 0.0, 0.1, (0.2, 0.2, 0.2)),
            SceneObject("apple_1", "apple", 0.5, 0.0, 0.1, (0.1, 0.1, 0.1)),  # no model: left out
        ]
    )
    rgb, depth = overlay.render(np.array([0.0, 0.0, 0.1]), LOOK_ALONG_X)
    overlay.close()
    assert depth[24, 32] == pytest.approx(0.9, abs=0.02)  # front face of the box at x = 0.9 m
    assert np.isinf(depth[0, 0])
    assert rgb[24, 32, 0] > rgb[24, 32, 2]  # red texture


def test_moved_objects_are_moved_not_rebuilt_and_turn(tmp_path):
    pytest.importorskip("mujoco")
    from sim_cameras.overlay import ObjectOverlay  # pylint: disable=import-outside-toplevel

    _cube_model(tmp_path / "box")
    overlay = ObjectOverlay(str(tmp_path), {"cup": "box"}, (64, 48), 45.0)
    cup = SceneObject("cup_1", "cup", 1.0, 0.0, 0.1, (0.2, 0.2, 0.2))
    overlay.set_objects([cup])
    renderer = overlay._renderer  # pylint: disable=protected-access
    lying = (0.7071, 0.0, 0.0, 0.7071)  # turned 90 deg about x
    overlay.set_objects([SceneObject("cup_1", "cup", 2.0, 0.0, 0.1, (0.2, 0.2, 0.2), lying)])
    assert overlay._renderer is renderer  # pylint: disable=protected-access
    _, depth = overlay.render(np.array([0.0, 0.0, 0.1]), LOOK_ALONG_X)
    overlay.close()
    assert depth[24, 32] == pytest.approx(1.9, abs=0.02)  # front face of the box at x = 1.9 m
