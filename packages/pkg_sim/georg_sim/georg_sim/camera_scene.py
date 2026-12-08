"""Build the lit camera scene and transform optical poses for the renderer."""

import math
import os
import re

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
