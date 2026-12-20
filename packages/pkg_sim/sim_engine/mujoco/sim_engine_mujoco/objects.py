"""Objects put into the simulated world while it runs. No ROS in here.

- Furniture: named furniture of the map with the height of its top
- ObjectRequest: put, move or remove one object
- furniture: the furniture of a parsed map that objects can stand on
- place_object: the object list after a request
"""

from dataclasses import dataclass

from sim_worlds.footprint import centroid
from sim_worlds.scene_object import SceneObject
from sim_worlds.world import Point

# bounding box [m] of a class as YOLO names it (COCO and Georg's model); others get DEFAULT_SIZE_M
SIZES_M = {
    "cup": (0.08, 0.08, 0.10),
    "bottle": (0.07, 0.07, 0.25),
    "wine_glass": (0.08, 0.08, 0.20),
    "bowl": (0.15, 0.15, 0.07),
    "apple": (0.08, 0.08, 0.08),
    "orange": (0.08, 0.08, 0.08),
    "banana": (0.18, 0.04, 0.04),
    "vase": (0.12, 0.12, 0.25),
    "cornflakes": (0.20, 0.06, 0.28),
    "sponge": (0.07, 0.13, 0.02),
}
DEFAULT_SIZE_M = (0.1, 0.1, 0.1)


@dataclass(frozen=True)
class Furniture:
    """Furniture an object can stand on, in the map frame."""

    outline: list[Point]
    top_z: float  # metres above the floor


@dataclass(frozen=True)
class ObjectRequest:
    """Put, move or remove one object."""

    name: str  # unique; an object of this name is moved
    class_id: str  # empty removes the object
    on: str  # furniture name; empty: x, y, z are map coordinates
    x: float  # metres; on furniture: offset from the centre of its outline
    y: float
    z: float  # metres above the floor; ignored on furniture


def furniture(data: dict) -> dict[str, Furniture]:
    """Reads the furniture that objects can stand on.

    Args:
        data: Parsed map YAML; furniture polygons with `top_z_m` count.

    Returns:
        Furniture name -> outline and top.
    """
    return {
        entry["name"]: Furniture([tuple(p) for p in entry["points"]], float(entry["top_z_m"]))
        for entry in data.get("polygons") or []
        if entry.get("type") == "furniture" and "top_z_m" in entry
    }


def place_object(
    objects: list[SceneObject], request: ObjectRequest, tops: dict[str, Furniture]
) -> list[SceneObject]:
    """Returns the objects after putting, moving or removing one.

    Args:
        objects: Objects in the world now.
        request: What to do.
        tops: Furniture objects can stand on (see furniture).

    Returns:
        The new object list; a moved or new object comes last.

    Raises:
        ValueError: The request has no name, names unknown furniture or removes nothing.
    """
    if not request.name:
        raise ValueError("an object needs a name")
    others = [o for o in objects if o.name != request.name]
    if not request.class_id:
        if len(others) == len(objects):
            raise ValueError(f"there is no object {request.name}")
        return others
    size = SIZES_M.get(request.class_id, DEFAULT_SIZE_M)
    x, y, floor = request.x, request.y, request.z
    if request.on:
        if request.on not in tops:
            raise ValueError(f"no furniture {request.on}; known: {', '.join(sorted(tops))}")
        cx, cy = centroid(tops[request.on].outline)
        x, y, floor = cx + x, cy + y, tops[request.on].top_z
    return others + [SceneObject(request.name, request.class_id, x, y, floor + size[2] / 2, size)]
