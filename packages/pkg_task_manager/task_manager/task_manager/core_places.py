"""Named places of a world: where Georg drives and what is near an object. No ROS in here.

- places_from_world: name -> (x, y) of every place in a world file's content
- nearest_place: the place closest to a point
- landmarks: points that name a place, its furniture where there is one
- furniture_centres: centre of the furniture polygon named like a place
- Known: what is known about the world, places, what to face there, object classes
- place_goal: goal at a place facing the way there, and the turn to face its furniture
"""

import math
from dataclasses import dataclass

Places = dict[str, tuple[float, float]]  # name -> x, y in the map frame [m]
MIN_TURN_RAD = 0.05  # smaller turns after arrival are skipped (also float rest of 1e-16)


@dataclass(frozen=True)
class Known:
    """What the task manager knows about the world.

    Attributes:
        places: Places Georg can drive to.
        object_classes: Class names the perception reports, e.g. ("bottle", "mug").
        look_at: Place name -> x, y Georg faces there (its furniture); missing = the way.
    """

    places: Places
    object_classes: tuple[str, ...]
    look_at: Places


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


def furniture_centres(world: dict, places: Places) -> Places:
    """Finds the furniture of each place: the polygon with the same name as the place.

    Args:
        world: Parsed world file with a "polygons" list (name, points).
        places: Places of the world.

    Returns:
        Place name -> centre (x, y) of its polygon's corners [m], only places with one.
    """
    return {
        polygon["name"]: (
            sum(point[0] for point in polygon["points"]) / len(polygon["points"]),
            sum(point[1] for point in polygon["points"]) / len(polygon["points"]),
        )
        for polygon in world.get("polygons", [])
        if polygon["name"] in places
    }


def landmarks(places: Places, look_at: Places) -> Places:
    """Points that stand for the places when naming where an object is.

    Objects lie on furniture, so a place with furniture is named by the furniture's centre,
    not by the spot where Georg stands.

    Args:
        places: Standing spots of the places.
        look_at: Furniture centres of the places that have furniture.

    Returns:
        Place name -> point [m].
    """
    return {**places, **look_at}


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


def place_goal(
    start: tuple[float, float, float] | None,
    position: tuple[float, float],
    look_at: tuple[float, float] | None,
) -> tuple[tuple[float, float, float], float]:
    """Goal at a place facing the way there, and the turn after arrival to face look_at.

    Facing the furniture already in the Nav2 goal made the controller give up at the table
    spot (results/2026-12-10/p7_regression_agent_3), so the turn comes after arrival.

    Args:
        start: Georg's (x, y, yaw_deg) in the map frame; None keeps yaw 0.
        position: x, y of the place [m].
        look_at: x, y Georg faces there (its furniture); None = no turn.

    Returns:
        (x, y, yaw_deg) of the goal and the turn [rad], counterclockwise, within [-pi, pi];
        0 below MIN_TURN_RAD.
    """
    x, y = position
    yaw = 0.0 if start is None else math.atan2(y - start[1], x - start[0])
    if look_at is None:
        return (x, y, math.degrees(yaw)), 0.0
    turn = math.atan2(look_at[1] - y, look_at[0] - x) - yaw
    turn = math.atan2(math.sin(turn), math.cos(turn))
    return (x, y, math.degrees(yaw)), turn if abs(turn) >= MIN_TURN_RAD else 0.0
