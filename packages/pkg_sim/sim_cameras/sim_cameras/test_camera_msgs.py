import math

import numpy as np
import pytest

from sim_cameras.camera_msgs import camera_info, compressed_image, depth_image, mount_transforms


def test_optical_frame_looks_along_the_camera_x_axis():
    mount, optical = mount_transforms(
        ("base_link", "cam_link", "cam_optical"), (0.1, 0, 1.2), (0, 0.5, 0)
    )
    assert (mount.header.frame_id, mount.child_frame_id) == ("base_link", "cam_link")
    assert mount.transform.translation.z == pytest.approx(1.2)
    assert mount.transform.rotation.y == pytest.approx(math.sin(0.25))
    q = optical.transform.rotation
    assert (q.x, q.y, q.z, q.w) == pytest.approx((-0.5, 0.5, -0.5, 0.5))


def test_depth_image_is_16uc1_little_endian():
    msg = depth_image(np.array([[1, 513]], dtype=np.uint16), "cam_optical")
    assert (msg.encoding, msg.width, msg.height, msg.step) == ("16UC1", 2, 1, 4)
    assert bytes(msg.data) == b"\x01\x00\x01\x02"


def test_camera_info_projection_matches_intrinsics():
    info = camera_info("cam_optical", 640, 360, math.radians(90))
    assert info.k[0] == pytest.approx(320) and info.p[2] == pytest.approx(320)
    assert info.header.frame_id == "cam_optical"


def test_compressed_image_is_a_jpeg_of_the_pixels():
    msg = compressed_image(np.zeros((4, 6, 3), dtype=np.uint8), "cam_optical", 80)
    assert (msg.format, msg.header.frame_id) == ("jpeg", "cam_optical")
    assert bytes(msg.data[:2]) == b"\xff\xd8"
