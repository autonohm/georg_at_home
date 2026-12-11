"""Prepares a URDF for MoveIt tools such as reachability_map. Pure logic, no ROS.

- chain_joints: the joints between two links
- bound_continuous: gives continuous joints position limits (MoveIt cannot limit them by config)
"""

import xml.etree.ElementTree as ET


def chain_joints(urdf: str, base: str, tip: str) -> list[str]:
    """Lists the joints from a base link to a tip link.

    Args:
        urdf: URDF XML.
        base: Name of the first link.
        tip: Name of the last link.

    Returns:
        Joint names, base first.

    Raises:
        ValueError: The tip is not below the base.
    """
    parent = {
        j.find("child").get("link"): (j.get("name"), j.find("parent").get("link"))
        for j in ET.fromstring(urdf).iter("joint")
    }
    joints, link = [], tip
    while link != base:
        if link not in parent:
            raise ValueError(f"{tip} is not below {base}")
        name, link = parent[link]
        joints.append(name)
    return joints[::-1]


def bound_continuous(urdf: str, joints: list[str], lower: float, upper: float) -> str:
    """Turns continuous joints into revolute joints with position limits.

    Args:
        urdf: URDF XML.
        joints: Joints to limit; joints that are not continuous stay as they are.
        lower: Lowest angle [rad].
        upper: Highest angle [rad].

    Returns:
        The changed URDF XML.
    """
    robot = ET.fromstring(urdf)
    for joint in robot.iter("joint"):
        if joint.get("name") not in joints or joint.get("type") != "continuous":
            continue
        joint.set("type", "revolute")
        limit = joint.find("limit")
        if limit is None:
            limit = ET.SubElement(joint, "limit", effort="1.0", velocity="1.0")
        limit.set("lower", str(lower))
        limit.set("upper", str(upper))
    return ET.tostring(robot, encoding="unicode")
