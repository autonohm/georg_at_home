"""Objects placed in a simulated world, read from the map's ``scene_objects``. No ROS in here.

- SceneObject: category, pose and size of one object in the map frame
- scene_objects: reads the scene objects of a parsed map
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SceneObject:
    """An object placed in the simulated world, in the map frame."""

    name: str
    category: str  # class id, e.g. "bottle"
    x: float  # metres
    y: float
    z: float
    size: tuple[float, float, float]  # bounding box in metres
    orientation: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0)  # quaternion x, y, z, w


def scene_objects(data: dict) -> list[SceneObject]:
    """Reads the scene objects of a parsed map YAML.

    Args:
        data: Parsed map YAML with an optional `scene_objects` mapping of name to
            `category`, `position` [x, y, z] in map and `dimensions_m` [x, y, z].

    Returns:
        All scene objects that have a position, in file order.
    """
    objects = []
    for name, entry in (data.get("scene_objects") or {}).items():
        if "position" not in entry:
            continue
        x, y, z = (list(map(float, entry["position"])) + [0.0, 0.0, 0.0])[:3]
        size = tuple((list(entry.get("dimensions_m") or []) + [0.0, 0.0, 0.0])[:3])
        objects.append(SceneObject(name, entry.get("category", ""), x, y, z, size))
    return objects
