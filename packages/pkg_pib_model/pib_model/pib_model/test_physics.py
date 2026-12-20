"""Tests without ROS: Georg's physics URDF (base boxes, masses, pib meshes as OBJ)."""

import json
import os
import re
import xml.etree.ElementTree as ET

import pytest

from pib_model.description import Mount
from pib_model.physics import PARTS, Box, add_base_physics, physics_urdf

GEORG = """<robot name="georg">
  <link name="base_footprint"/>
  <link name="base_link"><visual><geometry>
    <mesh filename="package://georg_description/meshes/Basis/Basis.obj"/></geometry></visual></link>
  <link name="leg_bottom_link"/>
  <link name="pib_waist_link"/>
  <link name="wheel_link"/>
  <joint name="base_joint" type="fixed"><parent link="base_footprint"/><child link="base_link"/></joint>
  <joint name="wheel_joint" type="continuous"><parent link="base_link"/><child link="wheel_link"/>
    <axis xyz="0 1 0"/></joint>
</robot>"""

PIB = """<robot name="pib">
  <link name="root"><visual><geometry>
    <mesh filename="package://pib/meshes/body.glb"/></geometry></visual></link>
</robot>"""


def test_base_and_column_are_separate_boxes_from_the_plan():
    assert PARTS["base_link"].size == (0.50, 0.40, 0.09)
    assert PARTS["leg_bottom_link"].size == (0.25, 0.20, 0.85)
    # the column stands on base_link's top: its box starts at its own frame
    assert PARTS["leg_bottom_link"].xyz == (0.0, 0.0, 0.425)


def test_box_parts_get_collision_and_mass():
    parts = {
        "base_link": Box((0.5, 0.4, 0.1)),
        "leg_bottom_link": Box((0.2, 0.2, 0.8), (0, 0, 0.4)),
    }
    out = ET.fromstring(add_base_physics(GEORG, parts, {"base_link": 22.0, "leg_bottom_link": 8.0}))
    base = out.find("link[@name='base_link']")
    assert base.find("collision/geometry/box").get("size") == "0.5 0.4 0.1"
    assert float(base.find("inertial/mass").get("value")) == 22.0
    # solid box: ixx = m (y² + z²) / 12
    assert float(base.find("inertial/inertia").get("ixx")) == pytest.approx(22.0 * 0.17 / 12)
    column = out.find("link[@name='leg_bottom_link']")
    assert column.find("collision/origin").get("xyz") == "0 0 0.4"
    assert column.find("inertial/origin").get("xyz") == "0 0 0.4"


def test_physics_urdf_uses_obj_meshes_and_drops_base_visuals():
    mount = Mount(xyz=(0.1, 0.0, 0.6))
    masses = {"base_link": 22.0, "leg_bottom_link": 8.0}
    out = physics_urdf(GEORG, PIB, mount, masses)
    assert 'filename="meshes/body.obj"' in out
    assert "georg_description" not in out
    robot = ET.fromstring(out)
    assert robot.find("joint[@name='pib_mount_joint']/child").get("link") == "root"
    assert float(robot.find("link[@name='leg_bottom_link']/inertial/mass").get("value")) == 8.0
    # the base moves as a whole in the simulator; massless wheels would be free bodies
    assert robot.find("joint[@name='wheel_joint']").get("type") == "fixed"


REAL_PIB_3D = os.environ.get("PIB_3D_DIR")
REAL_MAPPING = os.environ.get("PIB_MODEL_DIR")


@pytest.mark.skipif(not (REAL_PIB_3D and REAL_MAPPING), reason="set PIB_3D_DIR and PIB_MODEL_DIR")
def test_control_urdf_joints_are_the_mapping_joints():
    with open(os.path.join(REAL_PIB_3D, "pib.control.urdf"), encoding="utf-8") as f:
        joints = set(re.findall(r'<joint name="([^"]+)"', f.read()))
    with open(os.path.join(REAL_MAPPING, "mapping.json"), encoding="utf-8") as f:
        mapped = {j["urdfJoint"] for j in json.load(f)["joints"]}
    assert joints == mapped
