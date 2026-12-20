"""ROS messages of a simulated RGB-D camera: colour and depth image, calibration, mount.

- compressed_image: JPEG of the rendered colour image
- camera_info: pinhole calibration of the rendered image
- depth_image: 16UC1 depth in millimetres (REP 118, like RGB-D drivers)
- mount_transforms: base -> camera link -> optical frame, as a driver and the URDF publish them
"""

import io
import math
from collections.abc import Sequence

import numpy as np
import PIL.Image
from geometry_msgs.msg import TransformStamped
from sensor_msgs.msg import CameraInfo, CompressedImage, Image

import mujoco
from sim_cameras.camera_scene import intrinsics

# camera link (x forward, z up, REP 103) -> optical frame (z forward, x right, y down)
OPTICAL_RPY = (-math.pi / 2, 0.0, -math.pi / 2)


def compressed_image(pixels: np.ndarray, frame: str, quality: int) -> CompressedImage:
    """JPEG message of a colour image (PIL by module name: sensor_msgs has an Image too).

    Args:
        pixels: RGB image, height x width x 3, uint8.
        frame: Optical frame id.
        quality: JPEG quality 1-95.
    Returns:
        The compressed image message without stamp.
    """
    buf = io.BytesIO()
    PIL.Image.fromarray(pixels).save(buf, format="JPEG", quality=quality)
    msg = CompressedImage(format="jpeg", data=buf.getvalue())
    msg.header.frame_id = frame
    return msg


def camera_info(frame: str, width: int, height: int, hfov_rad: float) -> CameraInfo:
    """Calibration of an ideal pinhole camera without distortion.

    Args:
        frame: Optical frame id.
        width: Image width in pixels.
        height: Image height in pixels.
        hfov_rad: Horizontal field of view in radians.
    Returns:
        CameraInfo without stamp.
    """
    fx, fy, cx, cy = intrinsics(width, height, hfov_rad)
    info = CameraInfo(width=width, height=height, distortion_model="plumb_bob")
    info.header.frame_id = frame
    info.d = [0.0] * 5
    info.k = [fx, 0.0, cx, 0.0, fy, cy, 0.0, 0.0, 1.0]
    info.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
    info.p = [fx, 0.0, cx, 0.0, 0.0, fy, cy, 0.0, 0.0, 0.0, 1.0, 0.0]
    return info


def depth_image(depth: np.ndarray, frame: str) -> Image:
    """Wrap a millimetre depth image.

    Args:
        depth: uint16 image in millimetres.
        frame: Optical frame id.
    Returns:
        Image with encoding 16UC1, without stamp.
    """
    height, width = depth.shape
    msg = Image(height=height, width=width, encoding="16UC1", step=width * 2)
    msg.header.frame_id = frame
    msg.data = depth.astype("<u2").tobytes()
    return msg


def mount_transforms(
    frames: Sequence[str], xyz: Sequence[float], rpy: Sequence[float]
) -> list[TransformStamped]:
    """Static transforms of a camera mount.

    Args:
        frames: Parent frame, camera link and optical frame.
        xyz: Position of the camera link in the parent frame in metres.
        rpy: Orientation of the camera link (roll, pitch, yaw) in radians.
    Returns:
        parent -> link and link -> optical transforms, without stamps.
    """
    parent, link, optical = frames
    return [_transform(parent, link, xyz, rpy), _transform(link, optical, (0, 0, 0), OPTICAL_RPY)]


def _transform(
    parent: str, child: str, xyz: Sequence[float], rpy: Sequence[float]
) -> TransformStamped:
    tf = TransformStamped()
    tf.header.frame_id, tf.child_frame_id = parent, child
    tf.transform.translation.x, tf.transform.translation.y, tf.transform.translation.z = (
        float(v) for v in xyz
    )
    wxyz = np.zeros(4)
    mujoco.mju_euler2Quat(wxyz, list(rpy), "XYZ")  # fixed axes, like URDF rpy
    q = tf.transform.rotation
    q.w, q.x, q.y, q.z = (float(v) for v in wxyz)
    return tf
