"""Read GLB geometry and estimate bounds of the articulated model."""

import json
import math
import os
import struct

ROOT_LINK = "root"
Matrix = list[list[float]]
Bounds = tuple[list[float], list[float]]


def glb_bounds(path: str) -> Bounds:
    """Read bounds for the position accessors in a GLB mesh.

    Args:
        path: GLB mesh path.
    Returns:
        Minimum and maximum coordinates in mesh units.
    """
    gltf = _read_glb(path)
    positions = [
        gltf["accessors"][prim["attributes"]["POSITION"]]
        for mesh in gltf.get("meshes", [])
        for prim in mesh.get("primitives", [])
    ]
    return (
        [min((acc["min"][i] for acc in positions), default=math.inf) for i in range(3)],
        [max((acc["max"][i] for acc in positions), default=-math.inf) for i in range(3)],
    )


def triangle_count(path: str) -> int:
    """Count triangles in a GLB mesh.

    Args:
        path: GLB mesh path.
    Returns:
        Triangle count based on the index or position accessor.
    """
    gltf = _read_glb(path)
    total = 0
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            index = primitive.get("indices")
            if index is None:
                index = primitive["attributes"]["POSITION"]
            total += gltf["accessors"][index]["count"] // 3
    return total


def _read_glb(path: str) -> dict:
    with open(path, "rb") as stream:
        magic, _version, _total, chunk_length, chunk_type = struct.unpack(
            "<4sIIII", stream.read(20)
        )
        if magic != b"glTF" or chunk_type != 0x4E4F534A:
            raise ValueError(f"{path}: expected a GLB with a JSON first chunk")
        return json.loads(stream.read(chunk_length))


def _rpy_matrix(roll: float, pitch: float, yaw: float) -> Matrix:
    cr, sr, cp, sp, cy, sy = (
        math.cos(roll),
        math.sin(roll),
        math.cos(pitch),
        math.sin(pitch),
        math.cos(yaw),
        math.sin(yaw),
    )
    return [
        [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
        [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
        [-sp, cp * sr, cp * cr],
    ]


def _transform(xyz: list[float], rpy: list[float]) -> Matrix:
    r = _rpy_matrix(*rpy)
    return [r[0] + [xyz[0]], r[1] + [xyz[1]], r[2] + [xyz[2]], [0, 0, 0, 1]]


def _mul(a: Matrix, b: Matrix) -> Matrix:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def _apply(t: Matrix, p: list[float]) -> list[float]:
    return [t[i][0] * p[0] + t[i][1] * p[1] + t[i][2] * p[2] + t[i][3] for i in range(3)]


def zero_pose_link_transforms(model: dict) -> dict[str, Matrix]:
    """Compute each link transform with all joints at zero.

    Args:
        model: Parsed pib model.
    Returns:
        Homogeneous transforms from the root, keyed by link name.
    """
    children = {}
    for joint in model["joints"]:
        children.setdefault(joint["parent"], []).append(joint)
    world = {ROOT_LINK: _transform([0, 0, 0], [0, 0, 0])}
    stack = [ROOT_LINK]
    while stack:
        parent = stack.pop()
        for joint in children.get(parent, []):
            o = joint.get("origin", {})
            local = _transform(o.get("xyz", [0, 0, 0]), o.get("rpy", [0, 0, 0]))
            world[joint["child"]] = _mul(world[parent], local)
            stack.append(joint["child"])
    return world


def zero_pose_bounds(model: dict, bundle_dir: str) -> dict[str, Bounds]:
    """Compute each mesh bounding box with all joints at zero.

    Args:
        model: Parsed pib model.
        bundle_dir: Unpacked model directory.
    Returns:
        Minimum and maximum coordinates relative to the root, keyed by link.
    """
    world = zero_pose_link_transforms(model)
    result = {}
    for link in model["links"]:
        if not link.get("mesh") or link["name"] not in world:
            continue
        lo, hi = glb_bounds(os.path.join(bundle_dir, link["mesh"]))
        corners = [
            [x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])
        ]
        pts = [_apply(world[link["name"]], c) for c in corners]
        result[link["name"]] = (
            [min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)],
        )
    return result
