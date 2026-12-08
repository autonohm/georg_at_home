"""Convert the pib web robot model (pib-3d release zip) into a URDF.

The release zip of github.com/pib-rocks/pib-3d (the model Cerebra shows) contains
model.json (links with one GLB mesh each, joints with parent/child/origin/axis/limit),
mapping.json (motor -> URDF joint) and meshes/*.glb. model.json is already a URDF tree in
JSON form, reduced to 47 links, so the conversion is mechanical.

    python3 -m pib_model.convert <bundle dir> <out dir> [--package pib_model]

writes <out dir>/pib.urdf and copies meshes/ and mapping.json next to it.
"""

import argparse
import json
import math
import os
import shutil
import xml.etree.ElementTree as ET

from pib_model.mesh_geometry import (
    glb_bounds,
    triangle_count,
    zero_pose_bounds,
    zero_pose_link_transforms,
)

__all__ = [
    "glb_bounds",
    "load_bundle",
    "main",
    "model_to_urdf",
    "triangle_count",
    "zero_pose_bounds",
    "zero_pose_link_transforms",
]

# visual origin of GLB meshes: undoes the y-up -> z-up turn of glTF viewers (Lichtblick)
GLB_VISUAL_RPY = f"{-math.pi / 2:.9g} 0 0"


def _fmt(values: list[float]) -> str:
    return " ".join(f"{v:.9g}" for v in values)


def load_bundle(bundle_dir: str) -> tuple[dict, dict, dict]:
    """Read the three JSON files delivered with a model.

    Args:
        bundle_dir: Unpacked release directory.
    Returns:
        Model, mapping, and version dictionaries.
    """
    return tuple(
        _load_json(os.path.join(bundle_dir, name))
        for name in ("model.json", "mapping.json", "version.json")
    )


def model_to_urdf(
    model: dict,
    package: str = "pib_model",
    robot_name: str = "pib",
    model_dir: str = "model",
) -> str:
    """Convert model links and joints to URDF.

    Args:
        model: Parsed model.json.
        package: ROS package containing the meshes.
        robot_name: Robot name in the generated XML.
        model_dir: Package-relative directory containing the model.
    Returns:
        URDF XML.
    """
    robot = ET.Element("robot", name=robot_name)
    for link in _links_with_meshless_parents(model):
        _append_link(robot, link, f"package://{package}/{model_dir}")
    for joint in model["joints"]:
        _append_joint(robot, joint)
    ET.indent(robot)
    return '<?xml version="1.0"?>\n' + ET.tostring(robot, encoding="unicode") + "\n"


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as stream:
        return json.load(stream)


def _links_with_meshless_parents(model: dict) -> list[dict]:
    listed = {link["name"] for link in model["links"]}
    used = (name for joint in model["joints"] for name in (joint["parent"], joint["child"]))
    return model["links"] + [{"name": name} for name in dict.fromkeys(used) if name not in listed]


def _append_link(robot: ET.Element, link: dict, model_uri: str) -> None:
    element = ET.SubElement(robot, "link", name=link["name"])
    mesh = link.get("mesh")
    if not mesh:
        return
    visual = ET.SubElement(element, "visual")
    rpy = GLB_VISUAL_RPY if mesh.lower().endswith(".glb") else "0 0 0"
    ET.SubElement(visual, "origin", xyz="0 0 0", rpy=rpy)
    geometry = ET.SubElement(visual, "geometry")
    ET.SubElement(geometry, "mesh", filename=f"{model_uri}/{mesh}")


def _append_joint(robot: ET.Element, joint: dict) -> None:
    element = ET.SubElement(robot, "joint", name=joint["name"], type=joint["type"])
    ET.SubElement(element, "parent", link=joint["parent"])
    ET.SubElement(element, "child", link=joint["child"])
    origin = joint.get("origin", {})
    ET.SubElement(
        element,
        "origin",
        xyz=_fmt(origin.get("xyz", [0, 0, 0])),
        rpy=_fmt(origin.get("rpy", [0, 0, 0])),
    )
    if joint["type"] != "fixed":
        ET.SubElement(element, "axis", xyz=_fmt(joint.get("axis", [0, 0, 1])))
    if joint["type"] in ("revolute", "prismatic"):
        limit = joint.get("limit") or {}
        ET.SubElement(
            element,
            "limit",
            lower=f"{limit.get('lower', -math.pi):.9g}",
            upper=f"{limit.get('upper', math.pi):.9g}",
            effort="1",
            velocity="2",
        )


def main(argv: list[str] | None = None) -> None:
    """Convert a bundle into a URDF with its meshes and mapping.

    Args:
        argv: CLI arguments, or None to read the process arguments.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bundle")
    parser.add_argument("out")
    parser.add_argument("--package", default="pib_model")
    args = parser.parse_args(argv)
    model, _mapping, version = load_bundle(args.bundle)
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "pib.urdf"), "w", encoding="utf-8") as f:
        f.write(model_to_urdf(model, args.package))
    shutil.copytree(
        os.path.join(args.bundle, "meshes"), os.path.join(args.out, "meshes"), dirs_exist_ok=True
    )
    for name in ("mapping.json", "version.json"):
        shutil.copy(os.path.join(args.bundle, name), os.path.join(args.out, name))
    print(
        f"pib model {version.get('version')}: {len(model['links'])} links, "
        f"{len(model['joints'])} joints -> {args.out}"
    )


if __name__ == "__main__":
    main()
