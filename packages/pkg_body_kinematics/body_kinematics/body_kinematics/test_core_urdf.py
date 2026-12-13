import xml.etree.ElementTree as ET

from body_kinematics.core_urdf import bound_continuous, chain_joints

URDF = """<robot name="r">
  <link name="root"/><link name="a"/><link name="b"/><link name="other"/>
  <joint name="j1" type="continuous"><parent link="root"/><child link="a"/></joint>
  <joint name="j2" type="revolute"><parent link="a"/><child link="b"/>
    <limit lower="-1" upper="1" effort="1" velocity="1"/></joint>
  <joint name="j3" type="continuous"><parent link="root"/><child link="other"/></joint>
</robot>"""


def test_chain_joints_walks_from_base_to_tip():
    assert chain_joints(URDF, "root", "b") == ["j1", "j2"]


def test_bound_continuous_limits_only_continuous_joints_of_the_list():
    robot = ET.fromstring(bound_continuous(URDF, ["j1", "j2"], -1.5, 1.5))
    joints = {j.get("name"): j for j in robot.iter("joint")}
    assert joints["j1"].get("type") == "revolute"
    assert joints["j1"].find("limit").get("lower") == "-1.5"
    assert joints["j2"].find("limit").get("upper") == "1"  # already bounded: unchanged
    assert joints["j3"].get("type") == "continuous"  # not in the list
