"""Build Georg's physics URDF: base and column as boxes with mass, pib from pib.control.urdf.

- Box, PARTS: collision boxes of Georg's base and column (pib brings its own inertias)
- add_base_physics: adds box collision and solid-box inertia to named links
- physics_urdf: Georg base + pib with OBJ meshes, as simulators load it

    python3 -m pib_model.physics <georg.urdf> <pib-3d dir> <params.yaml> <out dir>

<pib-3d dir> holds pib.control.urdf and obj/ (its GLB meshes as OBJ); writes
<out dir>/georg_physics.urdf and <out dir>/meshes/.
"""

import argparse
import re
import shutil
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import yaml

from pib_model.description import Mount, combine

Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Box:
    """Solid box in metres, centred at xyz in its link frame."""

    size: Vector
    xyz: Vector = (0.0, 0.0, 0.0)


# EduArt base around base_link; the column stands on it up to leg_waist_link (0.848 m)
PARTS = {
    "base_link": Box((0.50, 0.40, 0.09)),
    "leg_bottom_link": Box((0.25, 0.20, 0.85), (0.0, 0.0, 0.425)),
}
PIB_MESH = re.compile(r'package://pib/meshes/([^"]+)\.glb')


def add_base_physics(urdf: str, parts: dict[str, Box], masses_kg: dict[str, float]) -> str:
    """Give links a box collision and the inertia of a solid box.

    Args:
        urdf: Robot description.
        parts: Box per link name.
        masses_kg: Mass per link name in kg, same keys as parts.
    Returns:
        URDF XML with collision and inertial elements on those links.
    """
    robot = ET.fromstring(urdf)
    for link in robot.findall("link"):
        box = parts.get(link.get("name"))
        if box is not None:
            _add_box(link, box, masses_kg[link.get("name")])
    return ET.tostring(robot, encoding="unicode")


def physics_urdf(georg_urdf: str, pib_urdf: str, mount: Mount, masses_kg: dict[str, float]) -> str:
    """Combine Georg's base and pib for a simulator.

    Args:
        georg_urdf: Georg's base description (georg_description).
        pib_urdf: pib.control.urdf of pib-3d.
        mount: Fixed transform from Georg's waist to pib's root.
        masses_kg: Masses of the PARTS links in kg.
    Returns:
        URDF XML; pib meshes as meshes/<name>.obj, Georg's own meshes dropped (boxes instead),
        Georg's wheels fixed.
    """
    georg = ET.fromstring(georg_urdf)
    for link in georg.findall("link"):
        for visual in link.findall("visual"):
            link.remove(visual)
    # the simulator moves the base as a whole; massless wheels would be free bodies
    for joint in georg.findall("joint"):
        joint.set("type", "fixed")
    pib = PIB_MESH.sub(r"meshes/\1.obj", pib_urdf)
    combined = combine(ET.tostring(georg, encoding="unicode"), pib, mount, hide_mesh="")
    return add_base_physics(combined, PARTS, masses_kg)


def _add_box(link: ET.Element, box: Box, mass: float) -> None:
    xyz = " ".join(f"{v:.9g}" for v in box.xyz)
    collision = ET.SubElement(link, "collision")
    ET.SubElement(collision, "origin", xyz=xyz, rpy="0 0 0")
    ET.SubElement(
        ET.SubElement(collision, "geometry"), "box", size=" ".join(f"{v:.9g}" for v in box.size)
    )
    inertial = ET.SubElement(link, "inertial")
    ET.SubElement(inertial, "origin", xyz=xyz, rpy="0 0 0")
    ET.SubElement(inertial, "mass", value=f"{mass:.9g}")
    x, y, z = box.size
    diagonal = {"ixx": y * y + z * z, "iyy": x * x + z * z, "izz": x * x + y * y}
    ET.SubElement(
        inertial,
        "inertia",
        **{k: f"{mass * v / 12:.9g}" for k, v in diagonal.items()},
        ixy="0",
        ixz="0",
        iyz="0",
    )


def main(argv: list[str] | None = None) -> None:
    """Write georg_physics.urdf and its meshes.

    Args:
        argv: Command line arguments; None reads sys.argv.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n", maxsplit=1)[0])
    for name in ("georg_urdf", "pib_3d", "params", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args(argv)
    params = yaml.safe_load(args.params.read_text(encoding="utf-8"))
    view = params["/pib_model"]["ros__parameters"]
    weights = params["/georg_physics"]["ros__parameters"]
    mount = Mount(view["waist_link"], "root", tuple(view["mount_xyz"]), tuple(view["mount_rpy"]))
    masses = {"base_link": weights["base_mass_kg"], "leg_bottom_link": weights["column_mass_kg"]}
    urdf = physics_urdf(
        args.georg_urdf.read_text(encoding="utf-8"),
        (args.pib_3d / "pib.control.urdf").read_text(encoding="utf-8"),
        mount,
        masses,
    )
    shutil.copytree(args.pib_3d / "obj", args.out / "meshes", dirs_exist_ok=True)
    (args.out / "georg_physics.urdf").write_text('<?xml version="1.0"?>\n' + urdf, encoding="utf-8")


if __name__ == "__main__":
    main()
