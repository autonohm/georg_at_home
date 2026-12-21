"""World of the simulation from an InteriorGS apartment: obstacles, rooms, places, objects (P6b).

No ROS and no files in here: the parsed dataset files come in as dicts and arrays.

- scene_objects: graspable things of labels.json for the simulated perception, with the box
  the camera cuts out of the splat when other labels stand in them (flowers in a vase)
- world_doc: map YAML with rooms, room and furniture places, objects and the splat
"""

from functools import partial

import numpy as np

from sim_worlds.interiorgs_grid import carve_doors, in_reach, obstacles, reach_map
from sim_worlds.interiorgs_places import free_spot, furniture_places, furniture_top, room_places
from sim_worlds.interiorgs_rooms import Item, items, room_polygons
from sim_worlds.map_yaml import world_yaml
from sim_worlds.world import Point, World

# Georg with the arms down is 0.58 m wide, but Nav2 needs room beside him: in the 0744 sim it
# drives through 0.8 m doors and stalls in a 0.7 m gap. 0.375 m lets gaps from 0.75 m through.
DOOR_RADIUS_M = 0.375
# labels.json -> object class of the simulated perception (COCO names, as YOLO reports them)
GRASPABLE = {
    "cup": "cup",
    "bottle": "bottle",
    "bowl": "bowl",
    "apple": "apple",
    "orange": "orange",
    "banana": "banana",
    "vase": "vase",
    "red_wine_glass": "wine_glass",
}
# flowers standing in a vase (same foot within SAME_STAND_M, reaching above it) belong to it;
# other labels never join an object (a bowl, a shelf, a tray)
ATTACHED_LABELS = {"plant"}
SAME_STAND_M = 0.03
# mass of the classes that are loose bodies in the physics world, the others stay fixed
LOOSE_MASS_KG = {
    "vase": 0.8,
    "cup": 0.3,
    "bowl": 0.3,
    "bottle": 0.4,
    "apple": 0.2,
    "orange": 0.2,
    "banana": 0.15,
    "wine_glass": 0.2,
}


def scene_objects(found: list[Item]) -> dict:
    """List the graspable things for the simulated perception.

    Args:
        found: Items of the apartment.
    Returns:
        ``<class>_<n>`` -> class, position and size in metres, in the format of the map YAML.
    """
    objects, counts = {}, {}
    for item in found:
        category = GRASPABLE.get(item.label)
        if not category:
            continue
        counts[category] = counts.get(category, 0) + 1
        corners = np.asarray(item.footprint)
        size = (*(corners.max(axis=0) - corners.min(axis=0)), item.z[1] - item.z[0])
        entry = {
            "category": category,
            "frame": "map",
            "position": [round(v, 3) for v in (*item.centre, (item.z[0] + item.z[1]) / 2)],
            "dimensions_m": [round(float(v), 3) for v in size],
        }
        standing = [other for other in found if _stands_in(other, item)]
        if standing:  # the camera cuts these out of the splat together with the object
            entry["cut_box_m"] = _box_around([item, *standing])
        objects[f"{category}_{counts[category]}"] = entry
    return objects


def _stands_in(other: Item, item: Item) -> bool:
    lo, hi = np.min(other.footprint, axis=0), np.max(other.footprint, axis=0)
    inside = bool(np.all(np.asarray(item.centre) > lo) and np.all(np.asarray(item.centre) < hi))
    above = other.z[1] > item.z[1]  # flowers stick out of their vase, a tray under a cup does not
    same_foot = abs(other.z[0] - item.z[0]) < SAME_STAND_M
    return other.label in ATTACHED_LABELS and inside and above and same_foot


def _box_around(found: list[Item]) -> list[list[float]]:
    corners = np.array([p for item in found for p in item.footprint])
    lo = [*corners.min(axis=0), min(item.z[0] for item in found)]
    hi = [*corners.max(axis=0), max(item.z[1] for item in found)]
    return [[round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi]]


def world_doc(
    structure: dict, labels: list[dict], occupancy: np.ndarray, meta: dict, splat: str
) -> dict:
    """Assemble the map YAML of an apartment.

    Args:
        structure: Parsed structure.json.
        labels: Parsed labels.json.
        occupancy: occupancy.png as array.
        meta: Parsed occupancy.json.
        splat: Splat file the camera renders, as a path inside the sim container.
    Returns:
        Data for sim_worlds.map_yaml.dump_map, with ``rooms``: name -> floor polygon.
    """
    found, rooms = items(labels), room_polygons(structure, labels)
    carved = carve_doors(occupancy, meta, structure.get("holes", []))
    polygons = obstacles(carved, meta)
    world = World([], polygons, [], {})
    home = "LivingRoom" if "LivingRoom" in rooms else next(iter(rooms))
    start = free_spot(rooms[home], world)
    can_reach = partial(in_reach, reach_map(carved, meta, start, DOOR_RADIUS_M), meta)
    places = room_places(rooms, world, can_reach)
    things, outlines = furniture_places(found, rooms, world, can_reach)
    source = "pkg_sim sim_worlds.interiorgs_world (InteriorGS)"
    doc = world_yaml(polygons, places | things, home, scene_objects(found), source)
    doc["polygons"] += [
        {
            "name": name,
            "type": "furniture",
            "frame": "map",
            "points": _points(outline),
            "top_z_m": round(furniture_top(outline, found), 3),
        }
        for name, outline in outlines.items()
    ]
    doc["rooms"] = {name: _points(polygon) for name, polygon in rooms.items()}
    return doc | {"camera_splat": splat, "camera_splat_floor_z": 0.0}


def _points(polygon: list[Point]) -> list[list[float]]:
    return [[round(float(x), 3), round(float(y), 3)] for x, y in polygon]
