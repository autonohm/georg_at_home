"""Named places of a world for the agent: where Georg can drive and what is near an object.

- places_from_world: name -> (x, y) of every place in a world file's content
- nearest_place: the place closest to a point
- Known: what the agent knows about the world, places and object classes
"""

import math
from dataclasses import dataclass

Places = dict[str, tuple[float, float]]  # name -> x, y in the map frame [m]


@dataclass(frozen=True)
class Known:
    """What the agent knows about the world.

    Attributes:
        places: Places Georg can drive to.
        object_classes: Class names the perception reports, e.g. ("bottle", "mug").
    """

    places: Places
    object_classes: tuple[str, ...]


def places_from_world(world: dict) -> Places:
    """Collects the places of a world (objects of type "place" in pkg_slam/maps/*.yaml).

    Args:
        world: Parsed world file with an "objects" mapping.

    Returns:
        Place name -> (x, y) in the map frame [m].
    """
    return {
        name: (float(item["position"][0]), float(item["position"][1]))
        for name, item in world.get("objects", {}).items()
        if item.get("type") == "place"
    }


def nearest_place(places: Places, x: float, y: float) -> str:
    """Finds the place closest to a point.

    Args:
        places: Place name -> (x, y) [m]; must not be empty.
        x: Point along x of the map frame [m].
        y: Point along y of the map frame [m].

    Returns:
        Name of the nearest place.
    """
    return min(places, key=lambda name: math.dist(places[name], (x, y)))
