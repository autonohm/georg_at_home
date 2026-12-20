"""Build map documents in the format of pkg_slam/maps and write them compactly.

Generated worlds have hundreds of polygons; one coordinate per line made them 10 000+ lines.

- room_places: one reachable place per room, named after its type
- world_yaml: map document with places, start and obstacles
- dump_map: YAML text of a map document, number lists and point lists in flow style
"""

import math
from collections.abc import Sequence

import numpy as np
import yaml

from sim_worlds.footprint import centroid
from sim_worlds.world import Point, World, _inside

MAP_MARGIN_M = 0.3
MAP_RESOLUTION_M = 0.05
PLACE_GRID_M = 0.1


class _MapDumper(yaml.SafeDumper):
    """SafeDumper that writes lists of numbers or of number lists on one line."""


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


def world_yaml(
    polygons: list[list[Point]],
    places: dict[str, Point],
    start: str,
    scene_objects: dict,
    source: str,
) -> dict:
    """Assemble the map YAML of a world.

    Args:
        polygons: Obstacle footprints in metres.
        places: Named places in metres.
        start: Place where the robot starts.
        scene_objects: Movable objects, name -> category, position and size.
        source: What made the map, e.g. ``pkg_sim sim_worlds.interiorgs_world (InteriorGS)``.
    Returns:
        Data for yaml.safe_dump.
    """
    objects = {n: {"type": "place", "frame": "map", "position": _xy(p)} for n, p in places.items()}
    objects["Start"] = {"type": "sim_start", "frame": "map", "position": _xy(places[start])}
    corners = [p for poly in polygons for p in poly] + list(places.values())
    return {
        "map": _map_info(np.array(corners), source),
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


def dump_map(doc: dict) -> str:
    """Turn a map document into YAML text, keys in their given order.

    Args:
        doc: Map document, e.g. from world_yaml.
    Returns:
        YAML text; ``yaml.safe_load`` gives ``doc`` back.
    """
    return yaml.dump(doc, Dumper=_MapDumper, sort_keys=False, width=float("inf"))


def _represent_list(dumper: yaml.SafeDumper, data: list) -> yaml.SequenceNode:
    flat = all(_is_number(v) or (isinstance(v, list) and all(map(_is_number, v))) for v in data)
    return dumper.represent_sequence("tag:yaml.org,2002:seq", data, flow_style=flat)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _map_info(points: np.ndarray, source: str) -> dict:
    lo, hi = points.min(axis=0) - MAP_MARGIN_M, points.max(axis=0) + MAP_MARGIN_M
    width, height = (round(float(v), 2) for v in hi - lo)
    return {
        "resolution": MAP_RESOLUTION_M,
        "origin": _xy(lo),
        "width_px": math.ceil(width / MAP_RESOLUTION_M),
        "height_px": math.ceil(height / MAP_RESOLUTION_M),
        "width_m": width,
        "height_m": height,
        "source": source,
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


_MapDumper.add_representer(list, _represent_list)
