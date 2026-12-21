"""Attach the movable pib to Georg's combined URDF for display."""
# Question was meinst du damit movable pib?
import xml.etree.ElementTree as ET
from dataclasses import dataclass

Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Mount:
    """Fixed transform using metres for position and radians for orientation."""

    parent: str = "pib_waist_link"
    child: str = "root"
    xyz: Vector = (0.0, 0.0, 0.0)
    rpy: Vector = (0.0, 0.0, 0.0)


def combine(
    georg_urdf: str, pib_urdf: str, mount: Mount = Mount(), hide_mesh: str = "pib_4S.stl"
) -> str:
    """Replace the rigid pib visual with the movable links and joints.

    Args:
        georg_urdf: Existing robot description.
        pib_urdf: Movable pib description.
        mount: Fixed transform between the two descriptions.
        hide_mesh: Filename fragment of the rigid pib mesh to remove.
    Returns:
        Combined URDF XML.
    Raises:
        ValueError: A link name occurs in both descriptions.
    """
    georg = ET.fromstring(georg_urdf)
    pib = ET.fromstring(pib_urdf)
    _remove_visual(georg, hide_mesh)
    clash = _link_names(georg) & _link_names(pib)
    if clash:
        raise ValueError(f"pib links already exist in the Georg model: {sorted(clash)}")
    georg.extend(element for element in pib if element.tag in ("link", "joint"))
    joint = ET.SubElement(georg, "joint", name="pib_mount_joint", type="fixed")
    ET.SubElement(joint, "parent", link=mount.parent)
    ET.SubElement(joint, "child", link=mount.child)
    ET.SubElement(joint, "origin", xyz=_format(mount.xyz), rpy=_format(mount.rpy))
    return '<?xml version="1.0"?>\n' + ET.tostring(georg, encoding="unicode")


def _remove_visual(robot: ET.Element, filename: str) -> None:
    if not filename:
        return
    for link in robot.findall("link"):
        for visual in link.findall("visual"):
            mesh = visual.find("geometry/mesh")
            if mesh is not None and filename in mesh.get("filename", ""):
                link.remove(visual)


def _link_names(robot: ET.Element) -> set[str | None]:
    return {link.get("name") for link in robot.findall("link")}


def _format(values: Vector) -> str:
    return " ".join(f"{value:.9g}" for value in values)
