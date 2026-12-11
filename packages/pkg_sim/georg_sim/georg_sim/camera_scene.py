"""Build the lit camera scene and transform optical poses for the renderer.

- add_visuals, add_meshes: light a world built from a map and load its furniture meshes
- is_full_model: a complete MJCF scene (MolmoSpaces) instead of a furniture snippet
- optical_pose, free_camera, rotation_matrix: camera pose for the renderers
- intrinsics, depth_mm: pinhole parameters and depth image of an RGB-D camera
"""

import math
import os
import re
import xml.etree.ElementTree as ET

import numpy as np

VISUALS = """
  <visual>
    <headlight ambient="0.35 0.35 0.35" diffuse="0.5 0.5 0.5" specular="0 0 0"/>
    <quality shadowsize="2048"/>
  </visual>
  <asset>
    <texture name="sky" type="skybox" builtin="gradient" rgb1="0.75 0.85 0.95"
             rgb2="0.95 0.95 0.97" width="256" height="256"/>
    <texture name="tiles" type="2d" builtin="checker" rgb1="0.82 0.78 0.72"
             rgb2="0.72 0.68 0.62" width="512" height="512"/>
    <material name="floor" texture="tiles" texrepeat="20 20"/>
  </asset>
"""


def add_visuals(xml: str) -> str:
    """Light the scene and tile the floor.

    Args:
        xml: Physics MJCF.
    Returns:
        MJCF for the renderer.
    """
    xml = xml.replace('<compiler angle="radian"/>', '<compiler angle="radian"/>' + VISUALS, 1)
    xml = xml.replace('rgba="0.9 0.9 0.9 1"/>', 'material="floor"/>', 1)
    xml = xml.replace(
        "<worldbody>",
        '<worldbody>\n    <light pos="4 0 6" dir="0 0 -1" '
        'diffuse="0.6 0.6 0.6" castshadow="false"/>',
        1,
    )
    return xml.replace('rgba="0.6 0.6 0.65 1"', 'rgba="0.93 0.93 0.9 1"')


def add_meshes(xml: str, visuals_file: str) -> str:
    """Load furniture into the render scene.

    Args:
        xml: Lit scene MJCF.
        visuals_file: World-specific mesh and geometry XML.
    Returns:
        MJCF with meshes in place of the collision boxes.
    """
    with open(visuals_file, encoding="utf-8") as fh:
        snippet = fh.read()
    assets = re.search(r"<asset>(.*?)</asset>", snippet, re.S).group(1)
    geoms = re.search(r"<worldbody>(.*?)</worldbody>", snippet, re.S).group(1)
    meshdir = os.path.dirname(os.path.abspath(visuals_file))
    xml = xml.replace(
        '<compiler angle="radian"/>', f'<compiler angle="radian" meshdir="{meshdir}"/>', 1
    )
    xml = xml.replace("</asset>", assets + "</asset>", 1)
    xml = xml.replace("<worldbody>", "<worldbody>" + geoms, 1)
    return re.sub(r'(<geom name="wall\d+"[^>]*?)rgba="[^"]*"', r'\1rgba="0 0 0 0"', xml)


def rotation_matrix(x: float, y: float, z: float, w: float) -> np.ndarray:
    """Convert a unit quaternion into a rotation matrix.

    Args:
        x: Quaternion x component.
        y: Quaternion y component.
        z: Quaternion z component.
        w: Scalar component.
    Returns:
        Three-dimensional rotation matrix.
    """
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def optical_pose(
    base_pos: np.ndarray, base_rot: np.ndarray, mount_pos: np.ndarray, mount_rot: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Place the camera's optical frame in the world.

    Args:
        base_pos: Robot base position in world metres.
        base_rot: Robot base rotation matrix in the world.
        mount_pos: Optical centre in the base frame, metres.
        mount_rot: Optical axes (x right, y down, z forward) as columns in the base frame.
    Returns:
        Optical centre in world metres and the optical axes as columns in the world.
    """
    return base_pos + base_rot @ mount_pos, base_rot @ mount_rot


def free_camera(position: np.ndarray, forward: np.ndarray) -> tuple:
    """Orient a MuJoCo camera along the optical axis.

    Args:
        position: Optical centre in world metres.
        forward: Optical forward vector in world coordinates.
    Returns:
        Look-at position, distance in metres and azimuth/elevation in degrees.
    """
    f = np.asarray(forward, dtype=float)
    f /= np.linalg.norm(f)
    azimuth = math.degrees(math.atan2(f[1], f[0]))
    elevation = math.degrees(math.asin(max(-1.0, min(1.0, f[2]))))
    distance = 1.0
    lookat = np.asarray(position, dtype=float) + f * distance
    return lookat, distance, azimuth, elevation


def is_full_model(path: str) -> bool:
    """Tell a complete MJCF scene from a ``<mujocoinclude>`` furniture snippet.

    Args:
        path: Scene file.
    Returns:
        True if the root element is ``<mujoco>``.
    """
    for _event, element in ET.iterparse(path, events=("start",)):
        return element.tag == "mujoco"
    return False


def intrinsics(width: int, height: int, hfov_rad: float) -> tuple[float, float, float, float]:
    """Pinhole parameters of a rendered image with square pixels.

    Args:
        width: Image width in pixels.
        height: Image height in pixels.
        hfov_rad: Horizontal field of view in radians.
    Returns:
        fx, fy, cx, cy in pixels.
    """
    f = width / 2 / math.tan(hfov_rad / 2)
    return f, f, width / 2, height / 2


def depth_mm(depth_m: np.ndarray, min_m: float, max_m: float) -> np.ndarray:
    """Convert a rendered depth image to millimetres like RGB-D camera drivers (REP 118).

    Args:
        depth_m: Distance along the optical axis in metres.
        min_m: Closest valid distance in metres.
        max_m: Farthest valid distance in metres.
    Returns:
        uint16 image in millimetres, 0 where the distance is out of range.
    """
    valid = (depth_m >= min_m) & (depth_m <= max_m)
    return np.where(valid, np.floor(np.where(valid, depth_m, 0) * 1000), 0).astype(np.uint16)
