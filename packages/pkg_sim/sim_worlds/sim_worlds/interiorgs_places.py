"""Places of an InteriorGS apartment where Georg can drive and turn (P6b). No ROS in here.

- free_spot: the free spot nearest to the centre of a room, e.g. where Georg starts
- room_places: one place per room, near its centre
- furniture_places: one place in front of each piece of furniture, named <room>_<thing>
- furniture_top: height of the top of a piece of furniture, where objects stand
"""

import math
from collections.abc import Callable

import numpy as np

from sim_worlds.footprint import centroid, convex_hull
from sim_worlds.interiorgs_rooms import Item, dining_chairs
from sim_worlds.world import Point, World, _dist_point_segment, _edges, _inside

# room to turn on a place: the farthest corner of Georg's arms-down footprint
# (x -0.30..0.39 m, y -0.29..0.28 m) is 0.49 m from base_footprint, plus 3 cm
CLEARANCE_M = 0.52
REACH_M = 0.9  # a furniture place is at most this far from the furniture
SPOT_GRID_M = 0.1
TABLE_TOP_M = 0.75  # a dining table only known from its chairs has no box: usual table height
Reach = Callable[[Point], bool]  # True for points Georg can drive to
# furniture of labels.json that becomes a place, as in the @Home arena (Sofa, Esstisch, ...)
THINGS = {
    "dining table": "DiningTable",
    "Multi person sofa": "Sofa",
    "sofa": "Sofa",
    "Sofa combination": "Sofa",
    "teatable": "CoffeeTable",
    "tea table": "CoffeeTable",
    "TV cabinet": "TvCabinet",
    "bed": "Bed",
    "Bed combination": "Bed",
    "bedside table": "BedsideTable",
    "Side table": "SideTable",
    "refrigerator": "Fridge",
    "fridge": "Fridge",
    "Gas stoves": "Stove",
    "Integrated cooktop": "Stove",
    "desk": "Desk",
    "bookshelf": "Bookshelf",
    "shelf": "Shelf",
    "washing_machine": "WashingMachine",
    "washing machine": "WashingMachine",
}


def free_spot(polygon: list[Point], world: World) -> Point | None:
    """Find the free spot nearest to the centre of a room, reachable or not.

    Args:
        polygon: Floor outline of the room in metres.
        world: Obstacles of the apartment.
    Returns:
        Spot in metres with room to turn, or None.
    """
    return _nearest(_grid(polygon), centroid(polygon), world, lambda _: True)


def room_places(rooms: dict[str, list[Point]], world: World, can_reach: Reach) -> dict[str, Point]:
    """Pick one place per room: the free spot nearest to its centre that Georg can reach.

    Args:
        rooms: Room name -> floor polygon in metres.
        world: Obstacles of the apartment.
        can_reach: True for points Georg can drive to.
    Returns:
        Room name -> place in metres; rooms without such a spot are left out.
    """
    places = {}
    for name, polygon in rooms.items():
        spot = _nearest(_grid(polygon), centroid(polygon), world, can_reach)
        if spot is not None:
            places[name] = spot
    return places


def furniture_places(
    found: list[Item], rooms: dict[str, list[Point]], world: World, can_reach: Reach
) -> tuple[dict[str, Point], dict[str, list[Point]]]:
    """Find a free standing spot in front of each piece of furniture that Georg can reach.

    Args:
        found: Items of the apartment.
        rooms: Room name -> floor polygon in metres.
        world: Obstacles of the apartment.
        can_reach: True for points Georg can drive to.
    Returns:
        Place name (``<room>_<thing>``) -> standing spot, and place name -> furniture outline.
    """
    places: dict[str, Point] = {}
    outlines: dict[str, list[Point]] = {}
    for name, (room, outline) in _things(found, rooms).items():
        ring = [
            p
            for p in _grid(room)
            if CLEARANCE_M < _distance(p, outline) <= REACH_M and not _inside(p, outline)
        ]
        spot = _nearest(ring, centroid(outline), world, can_reach)
        if spot is not None:
            places[name], outlines[name] = spot, outline
    return places, outlines


def furniture_top(outline: list[Point], found: list[Item]) -> float:
    """Height of the top of a piece of furniture.

    Args:
        outline: Outline of the furniture as furniture_places returns it.
        found: Items of the apartment.
    Returns:
        Top of the item with this outline in metres; TABLE_TOP_M for a table derived from chairs.
    """
    return next((i.z[1] for i in found if i.footprint == outline), TABLE_TOP_M)


def _things(found: list[Item], rooms: dict[str, list[Point]]) -> dict[str, tuple[list, list]]:
    things: dict[str, tuple[list, list]] = {}
    for room, polygon in rooms.items():
        inside = [i for i in found if _inside(i.centre, polygon)]
        pieces = [(THINGS[i.label], i.footprint) for i in inside if i.label in THINGS]
        chairs = dining_chairs(inside) if room.startswith("DiningRoom") else []
        if chairs and all(thing != "DiningTable" for thing, _ in pieces):
            # an unlabelled dining table stands between its chairs
            pieces.append(("DiningTable", convex_hull([p for c in chairs for p in c.footprint])))
        for thing, outline in pieces:
            name, n = f"{room}_{thing}", 2
            while name in things:
                name, n = f"{room}_{thing}_{n}", n + 1
            things[name] = (polygon, outline)
    return things


def _grid(polygon: list[Point]) -> list[Point]:
    xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
    points = (
        (round(float(x), 3), round(float(y), 3))
        for x in np.arange(min(xs), max(xs), SPOT_GRID_M)
        for y in np.arange(min(ys), max(ys), SPOT_GRID_M)
    )
    return [p for p in points if _inside(p, polygon)]


def _nearest(
    candidates: list[Point], centre: Point, world: World, can_reach: Reach
) -> Point | None:
    candidates = sorted(candidates, key=lambda p: math.dist(p, centre))
    return next((p for p in candidates if can_reach(p) and world.is_free(p, CLEARANCE_M)), None)


def _distance(point: Point, polygon: list[Point]) -> float:
    return min(_dist_point_segment(point, edge) for edge in _edges(polygon))
