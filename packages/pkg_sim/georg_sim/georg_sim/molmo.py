"""Turn a MolmoSpaces house (ProcTHOR / iTHOR MuJoCo scene) into a world of the simulation.

No MuJoCo in here: geometry comes in as vertex arrays, so the logic is testable without it.

- scene_objects: movable objects of the scene metadata with category, position and size
- room_places: one reachable place per room, named after its type
- random_lights, tint: repeatable domain randomization from one seed
- world_yaml: map YAML in the format of pkg_slam/maps
"""

import math
import random
import re
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from georg_sim.footprint import centroid
from georg_sim.world import Point, World, _inside

MAP_MARGIN_M = 0.3
MAP_RESOLUTION_M = 0.05
PLACE_GRID_M = 0.1


@dataclass(frozen=True)
class Light:
    """A point light of the camera scene."""

    pos: tuple[float, float, float]  # metres in the world
    diffuse: tuple[float, float, float]  # colour and brightness, 0..1


def snake_case(name: str) -> str:
    """Convert a THOR category such as ``DishSponge`` into ``dish_sponge``.

    Args:
        name: Category in CamelCase.
    Returns:
        Lower-case name with underscores.
    """
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


def scene_objects(metadata: dict, boxes: dict[str, tuple[tuple, tuple]]) -> dict:
    """List the movable objects of a scene for the simulated perception.

    Args:
        metadata: Parsed ``<scene>_metadata.json`` (body name -> category, is_static).
        boxes: Body name -> (centre, size) in metres, for the bodies in the scene.
    Returns:
        Scene objects keyed ``<category>_<n>`` in the format of the map YAML.
    """
    objects, counts = {}, {}
    for body, entry in sorted(metadata["objects"].items()):
        if entry["is_static"] or body not in boxes:
            continue
        category = snake_case(entry["category"])
        counts[category] = counts.get(category, 0) + 1
        centre, size = boxes[body]
        objects[f"{category}_{counts[category]}"] = {
            "category": category,
            "body": body,
            "frame": "map",
            "position": [round(float(v), 3) for v in centre],
            "dimensions_m": [round(float(v), 3) for v in size],
        }
    return objects


def room_places(rooms: list[dict], world: World, clearance_m: float) -> dict[str, Point]:
    """Pick one free place per room, as close to the room centre as possible.

    Args:
        rooms: ``rooms`` of the house JSON (``roomType``, ``floorPolygon`` with x/z in metres).
        world: Obstacles of the house.
        clearance_m: Free radius around the place in metres.
    Returns:
        Room type (numbered from the second room of a type) -> place in metres.
    """
    places: dict[str, Point] = {}
    for room in rooms:
        polygon = [(p["x"], p["z"]) for p in room["floorPolygon"]]
        spot = _free_spot(polygon, world, clearance_m)
        if spot is None:
            continue
        name, n = room["roomType"], 2
        while name in places:
            name, n = f"{room['roomType']}_{n}", n + 1
        places[name] = spot
    return places


def random_lights(rng: random.Random, rooms: list[list[Point]], height_m: float) -> list[Light]:
    """One ceiling light per room with random position, brightness and colour temperature.

    Args:
        rng: Seeded random generator.
        rooms: Room floor polygons in metres.
        height_m: Light height in metres.
    Returns:
        Lights in room order.
    """
    return [_random_light(rng, polygon, height_m) for polygon in rooms]


def tint(rgba: Sequence[float], rng: random.Random, spread: float) -> tuple:
    """Scale the colour of a material by a random factor per channel.

    Args:
        rgba: Colour 0..1 with alpha.
        rng: Seeded random generator.
        spread: Largest relative change, e.g. 0.2 for +-20 %.
    Returns:
        New colour; alpha unchanged.
    """
    rgb = (min(1.0, max(0.0, c * rng.uniform(1 - spread, 1 + spread))) for c in rgba[:3])
    return (*(round(c, 4) for c in rgb), rgba[3])


def world_yaml(
    polygons: list[list[Point]],
    places: dict[str, Point],
    start: str,
    scene_objects: dict,  # pylint: disable=redefined-outer-name  # the YAML key
    camera_scene: str,
) -> dict:
    """Assemble the map YAML of a world.

    Args:
        polygons: Obstacle footprints in metres.
        places: Named places in metres.
        start: Place where the robot starts.
        scene_objects: Movable objects (see scene_objects).
        camera_scene: MJCF the camera renders, as a path inside the sim container.
    Returns:
        Data for yaml.safe_dump.
    """
    objects = {n: {"type": "place", "frame": "map", "position": _xy(p)} for n, p in places.items()}
    objects["Start"] = {"type": "sim_start", "frame": "map", "position": _xy(places[start])}
    corners = [p for poly in polygons for p in poly] + list(places.values())
    return {
        "map": _map_info(np.array(corners)),
        "camera_scene": camera_scene,
        "objects": objects,
        "scene_objects": scene_objects,
        "polygons": [
            {
                "name": f"Hindernis_{i}",
                "type": "obstacle",
                "frame": "map",
                "points": [_xy(p) for p in poly],
            }
            for i, poly in enumerate(polygons)
        ],
    }


def _random_light(rng: random.Random, polygon: list[Point], height_m: float) -> Light:
    xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
    cx, cy = centroid(polygon)
    x = cx + rng.uniform(-0.2, 0.2) * (max(xs) - min(xs))
    y = cy + rng.uniform(-0.2, 0.2) * (max(ys) - min(ys))
    brightness, warmth = rng.uniform(0.25, 0.7), rng.uniform(-1.0, 1.0)
    colour = (1.0 + 0.1 * warmth, 1.0, 1.0 - 0.2 * warmth)
    diffuse = tuple(round(min(1.0, brightness * c), 3) for c in colour)
    return Light((round(x, 3), round(y, 3), height_m), diffuse)


def _map_info(points: np.ndarray) -> dict:
    lo, hi = points.min(axis=0) - MAP_MARGIN_M, points.max(axis=0) + MAP_MARGIN_M
    width, height = (round(float(v), 2) for v in hi - lo)
    return {
        "resolution": MAP_RESOLUTION_M,
        "origin": _xy(lo),
        "width_px": math.ceil(width / MAP_RESOLUTION_M),
        "height_px": math.ceil(height / MAP_RESOLUTION_M),
        "width_m": width,
        "height_m": height,
        "source": "pkg_sim georg_sim.molmo_world (MolmoSpaces)",
    }


def _free_spot(polygon: list[Point], world: World, clearance_m: float) -> Point | None:
    cx, cy = centroid(polygon)
    xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
    grid = [
        (round(x, 3), round(y, 3))
        for x in np.arange(min(xs), max(xs), PLACE_GRID_M)
        for y in np.arange(min(ys), max(ys), PLACE_GRID_M)
    ]
    grid.sort(key=lambda p: math.hypot(p[0] - cx, p[1] - cy))  # nearest free point wins
    return next((p for p in grid if _inside(p, polygon) and world.is_free(p, clearance_m)), None)


def _xy(p: Sequence[float]) -> list[float]:
    return [round(float(p[0]), 3), round(float(p[1]), 3)]
