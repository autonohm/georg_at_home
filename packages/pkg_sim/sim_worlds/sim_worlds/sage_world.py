"""MuJoCo world (MJCF) of a SAGE-3D apartment: walls, furniture hulls, loose objects. No ROS.

SAGE-3D (CC-BY-NC-4.0, never in git or an image) bakes small things into the furniture hull as
their own CoACD pieces: each connected piece belongs to the smallest label box holding its
centre (PLAN task 0). A piece of a loose object goes to its free body, all others stay static.

- usd_meshes: the triangle meshes of a collision USD in the world frame, without the floor plan
- owner: the smallest label box that holds a point
- world_mjcf: the apartment as MJCF, loose objects as free bodies named like the map's objects
"""

import numpy as np
import trimesh
from pxr import Usd, UsdGeom
from scipy.spatial import ConvexHull, QhullError

from sim_worlds.interiorgs import ATTACHED_LABELS, SAME_STAND_M
from sim_worlds.mjcf import OBJECT_COLLISION, scene_mjcf
from sim_worlds.sage_walls import Box, wall_boxes

FLOOR_PLAN = "SM_floorplan"  # floor, walls and ceiling in one mesh: walls come from structure.json
BOX_MARGIN_M = 0.01  # label boxes are tight, piece centres may lie just outside
MIN_VOLUME_M3 = 1e-7

Bounds = tuple[np.ndarray, np.ndarray]


def usd_meshes(usd_path: str) -> list[trimesh.Trimesh]:
    """Read the meshes of a collision USD, apart from the floor plan.

    Args:
        usd_path: SAGE-3D ``<id>_collision.usd`` (z up, metres, frame of labels.json).
    Returns:
        Triangle meshes in the world frame.
    """
    stage = Usd.Stage.Open(usd_path)
    cache = UsdGeom.XformCache()
    meshes = []
    for prim in stage.Traverse():
        if prim.GetTypeName() != "Mesh" or prim.GetName() == FLOOR_PLAN:
            continue
        mesh = UsdGeom.Mesh(prim)
        transform = np.array(cache.GetLocalToWorldTransform(prim)).T
        points = np.array(mesh.GetPointsAttr().Get(), dtype=float)
        points = points @ transform[:3, :3].T + transform[:3, 3]
        faces, start = [], 0
        indices = list(mesh.GetFaceVertexIndicesAttr().Get())
        for count in mesh.GetFaceVertexCountsAttr().Get():
            face = indices[start : start + count]
            faces += [[face[0], face[k], face[k + 1]] for k in range(1, count - 1)]
            start += count
        meshes.append(trimesh.Trimesh(points, np.array(faces), process=True))
    return meshes


def owner(point: np.ndarray, boxes: dict[str, Bounds]) -> str | None:
    """Find the smallest box that holds a point.

    Args:
        point: Point in metres.
        boxes: Lower and upper corner per label id.
    Returns:
        Label id, or None outside all boxes.
    """
    holding = [
        (float(np.prod(hi - lo)), name)
        for name, (lo, hi) in boxes.items()
        if np.all(point > lo - BOX_MARGIN_M) and np.all(point < hi + BOX_MARGIN_M)
    ]
    return min(holding)[1] if holding else None


def world_mjcf(
    usd_path: str, structure: dict, labels: list[dict], objects: dict, mass_kg: dict[str, float]
) -> str:
    """Build the physics world of an apartment.

    Args:
        usd_path: SAGE-3D collision USD of the apartment.
        structure: Parsed InteriorGS structure.json (walls and doors).
        labels: Parsed InteriorGS labels.json (ins_id, label, bounding_box corners).
        objects: The map's scene_objects (name -> category, position of the box centre,
            dimensions_m); those with a mass become free bodies of that name.
        mass_kg: Mass per loose object class in kilograms.
    Returns:
        MJCF XML.
    """
    boxes = {
        entry["ins_id"]: _bounds(entry["bounding_box"])
        for entry in labels
        if "bounding_box" in entry
    }
    loose = {name: obj for name, obj in objects.items() if obj["category"] in mass_kg}
    attached = {
        e["ins_id"] for e in labels if e["label"] in ATTACHED_LABELS and e["ins_id"] in boxes
    }
    body_of = _bodies(boxes, attached, loose)
    static, parts = [], {name: [] for name in loose}
    for mesh in usd_meshes(usd_path):
        for piece in mesh.split(only_watertight=False):
            hull = _hull(piece)
            if hull is not None:
                name = body_of.get(owner(piece.centroid, boxes))
                (parts[name] if name else static).append(hull)
    assets = [_mesh(f"static{i}", hull[0]) for i, hull in enumerate(static)]
    geoms = [_wall(i, box) for i, box in enumerate(wall_boxes(structure))]
    geoms += [
        f'<geom type="mesh" mesh="static{i}" rgba="0.6 0.55 0.5 1"/>' for i in range(len(static))
    ]
    bodies = []
    for name, hulls in parts.items():
        foot = _foot(loose[name])
        assets += [_mesh(f"{name}_{i}", hull[0] - foot) for i, hull in enumerate(hulls)]
        mass = mass_kg[loose[name]["category"]]
        bodies.append(_free_body(name, foot, hulls, mass, loose[name]["dimensions_m"]))
    return scene_mjcf("\n    ".join(geoms), "".join(bodies), "\n    ".join(assets))


def _bounds(corners: list[dict]) -> Bounds:
    points = np.array([[c["x"], c["y"], c["z"]] for c in corners], dtype=float)
    return points.min(axis=0), points.max(axis=0)


def _foot(obj: dict) -> np.ndarray:
    """Bottom centre of an object's box: the origin of its free body."""
    return np.array(obj["position"], dtype=float) - [0.0, 0.0, obj["dimensions_m"][2] / 2]


def _bodies(boxes: dict[str, Bounds], attached: set[str], loose: dict) -> dict[str, str]:
    """Label id -> loose object it belongs to: its own box and labels standing in it (flowers)."""
    body_of = {}
    for name, obj in loose.items():
        centre = np.array(obj["position"], dtype=float)
        foot, top = _foot(obj)[2], centre[2] + obj["dimensions_m"][2] / 2
        for label, (lo, hi) in boxes.items():
            own = np.allclose((lo + hi) / 2, centre, atol=0.02)
            stands = np.all(centre[:2] > lo[:2]) and np.all(centre[:2] < hi[:2]) and hi[2] > top
            if own or (label in attached and stands and abs(lo[2] - foot) < SAME_STAND_M):
                body_of[label] = name
    return body_of


def _hull(piece: trimesh.Trimesh) -> tuple[np.ndarray, float] | None:
    """Corner points and volume of a piece's convex hull; None for a flat piece."""
    if len(piece.vertices) < 4:
        return None
    try:
        hull = ConvexHull(piece.vertices)
    except QhullError:  # flat pieces (a rug, a picture) have no volume
        return None
    return (piece.vertices[hull.vertices], hull.volume) if hull.volume > MIN_VOLUME_M3 else None


def _mesh(name: str, vertices: np.ndarray) -> str:
    return f'<mesh name="{name}" vertex="{" ".join(f"{v:.4f}" for v in vertices.ravel())}"/>'


def _wall(i: int, box: Box) -> str:
    return (
        f'<geom name="wall{i}" type="box" pos="{" ".join(f"{v:.4f}" for v in box.centre)}" '
        f'euler="0 0 {box.yaw:.6f}" size="{" ".join(f"{v:.4f}" for v in box.half)}" '
        'rgba="0.6 0.6 0.65 1"/>'
    )


def _free_body(
    name: str, foot: np.ndarray, hulls: list[tuple[np.ndarray, float]], mass: float, size: list
) -> str:
    """A free body from the object's pieces, or a box of its size where SAGE has none."""
    volume = sum(part for _, part in hulls)
    geoms = "".join(
        f'\n      <geom type="mesh" mesh="{name}_{i}" mass="{mass * part / volume:.6f}" '
        f'{OBJECT_COLLISION} rgba="0.9 0.8 0.2 1"/>'
        for i, (_, part) in enumerate(hulls)
    )
    if not hulls:
        half = " ".join(f"{v / 2:.4f}" for v in size)
        geoms = (
            f'\n      <geom type="box" pos="0 0 {size[2] / 2:.4f}" size="{half}" mass="{mass}" '
            f'{OBJECT_COLLISION} rgba="0.9 0.8 0.2 1"/>'
        )
    pos = " ".join(f"{v:.4f}" for v in foot)
    return f'    <body name="{name}" pos="{pos}">\n      <freejoint name="{name}"/>{geoms}\n    </body>\n'
