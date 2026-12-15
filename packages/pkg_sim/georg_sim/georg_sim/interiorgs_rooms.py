"""Rooms of an InteriorGS apartment: outlines from structure.json, named after their furniture.

No ROS and no files in here: the parsed JSON comes in, so the rules are testable with pytest.
InteriorGS has room outlines but no room types; the furniture of labels.json tells them apart.

- Item: a labelled box of labels.json seen from above
- classify: the kinds of one room with the furniture points that anchor them
- split: an open-plan room cut halfway between its furniture groups (living, dining, kitchen)
- name_rooms: names like the MolmoSpaces maps, Bedroom, Bedroom_2, ...
- room_polygons: name -> floor polygon of every room of an apartment
"""

import math
from dataclasses import dataclass

import numpy as np

from georg_sim.footprint import _area, centroid, convex_hull, nearest_parts
from georg_sim.world import Point, _dist_point_segment, _edges, _inside

BED = {"bed", "Bed combination"}
TOILET = {"toilet", "Squatting toilets"}
SHOWER = {"shower head", "bathtub"}
# kinds that share one open room; the room is cut between their furniture groups
OPEN_PLAN = {
    "Kitchen": {
        "refrigerator",
        "fridge",
        "Gas stoves",
        "oven",
        "Integrated cooktop",
        "Smoke lampblack machine",
    },
    "DiningRoom": {"dining table"},
    "LivingRoom": {"sofa", "Multi person sofa", "Sofa combination", "tv", "television"},
}
# rooms without bed, toilet or open-plan furniture, in this order
SINGLE = (
    ("Office", {"desk"}),
    ("Laundry", {"washing_machine", "washing machine"}),
    ("Entrance", {"Shoe cabinet", "entrance hall cabinet"}),
)
CHAIR = "chair"
MIN_DINING_CHAIRS = 3  # dining tables are not always labelled, their chairs are
CHAIR_GROUP_M = 1.5  # chairs of one table stand at most this far from each other
WINDOW_REACH_M = 0.35  # a window this close to the outline is in the room's wall (0.24 m thick)
BALCONY_WINDOW_SHARE = 0.3  # balconies: >= 0.35 of the outline is window, other rooms <= 0.26


@dataclass(frozen=True)
class Item:
    """A labelled object of labels.json, seen from above."""

    label: str
    centre: Point  # x, y in metres
    footprint: list[Point]  # convex outline on the floor in metres
    z: tuple[float, float]  # lowest and highest point in metres


def items(labels: list[dict]) -> list[Item]:
    """Turn the boxes of labels.json into items; entries without a box are skipped.

    Args:
        labels: Parsed labels.json (label, bounding_box with eight corners x/y/z in metres).
    Returns:
        One item per labelled box.
    """
    found = []
    for entry in labels:
        box = entry.get("bounding_box")
        if not box:
            continue
        xyz = np.array([[c["x"], c["y"], c["z"]] for c in box], dtype=float)
        centre = (float(xyz[:, 0].mean()), float(xyz[:, 1].mean()))
        height = (float(xyz[:, 2].min()), float(xyz[:, 2].max()))
        found.append(Item(entry["label"], centre, convex_hull(xyz[:, :2].tolist()), height))
    return found


def classify(
    polygon: list[Point], found: list[Item], window_share_: float
) -> dict[str, list[Point]]:
    """Decide what a room is from the furniture inside it.

    Args:
        polygon: Floor outline of the room in metres.
        found: Items of the apartment; those with their centre in the room count.
        window_share_: Share of the room outline that is window (see window_share).
    Returns:
        Kind -> anchor points in metres; several kinds only for an open-plan room.
    """
    inside = [i for i in found if _inside(i.centre, polygon)]
    labels = {i.label for i in inside}
    middle = [centroid(polygon)]
    if labels & BED:
        return {"Bedroom": middle}
    if labels & TOILET:
        return {"Bathroom" if labels & SHOWER else "Toilet": middle}
    anchors = {
        kind: [i.centre for i in inside if i.label in names] for kind, names in OPEN_PLAN.items()
    }
    chairs = dining_chairs(inside)
    if chairs:
        mean = np.mean([c.centre for c in chairs], axis=0)
        anchors["DiningRoom"].append((float(mean[0]), float(mean[1])))
    anchors = {kind: points for kind, points in anchors.items() if points}
    if anchors:
        return anchors
    for kind, names in SINGLE:
        if labels & names:
            return {kind: middle}
    return {"Balcony" if window_share_ >= BALCONY_WINDOW_SHARE else "Hallway": middle}


def window_share(polygon: list[Point], holes: list[dict]) -> float:
    """Measure which share of a room's outline is window.

    Args:
        polygon: Floor outline of the room in metres.
        holes: ``holes`` of structure.json (type, profile corners x/y/z in metres).
    Returns:
        Window width on the outline divided by the outline length.
    """
    edges = _edges(polygon)
    width = 0.0
    for hole in holes:
        if hole["type"] != "WINDOW":
            continue
        corners = np.array(hole["profile"], dtype=float)[:, :2]
        centre = (float(corners[:, 0].mean()), float(corners[:, 1].mean()))
        if min(_dist_point_segment(centre, e) for e in edges) <= WINDOW_REACH_M:
            width += float(np.ptp(corners, axis=0).max())
    return width / sum(math.dist(a, b) for a, b in edges)


def split(polygon: list[Point], anchors: dict[str, list[Point]]) -> dict[str, list[Point]]:
    """Cut a room between its furniture groups: each point goes to the nearest group's mean.

    Args:
        polygon: Floor outline of the room in metres.
        anchors: Kind -> anchor points in metres (see classify).
    Returns:
        Kind -> its part of the room in metres; the room itself for a single kind.
    """
    if len(anchors) == 1:
        return {kind: polygon for kind in anchors}
    means = {kind: tuple(np.mean(points, axis=0).tolist()) for kind, points in anchors.items()}
    return nearest_parts(polygon, means)


def dining_chairs(inside: list[Item]) -> list[Item]:
    """Find the chairs around a dining table: the largest group of at least three close chairs.

    Args:
        inside: Items of one room.
    Returns:
        The chairs of the group, empty if there is none.
    """
    chairs = [i for i in inside if i.label == CHAIR]
    best: list[Item] = []
    for chair in chairs:
        near = [c for c in chairs if math.dist(c.centre, chair.centre) <= CHAIR_GROUP_M]
        if len(near) > len(best):
            best = near
    return best if len(best) >= MIN_DINING_CHAIRS else []


def name_rooms(parts: list[tuple[str, list[Point]]]) -> dict[str, list[Point]]:
    """Name rooms by kind, numbered from the second-largest room of a kind.

    Args:
        parts: (kind, floor polygon in metres) per room.
    Returns:
        Name (Bedroom, Bedroom_2, ...) -> floor polygon.
    """
    named = {}
    for kind in sorted({k for k, _ in parts}):
        polygons = sorted((p for k, p in parts if k == kind), key=_area, reverse=True)
        for n, polygon in enumerate(polygons, start=1):
            named[kind if n == 1 else f"{kind}_{n}"] = polygon
    return named


def room_polygons(structure: dict, labels: list[dict]) -> dict[str, list[Point]]:
    """Name every room of an apartment and split its open-plan rooms.

    Args:
        structure: Parsed structure.json (rooms with profile, holes).
        labels: Parsed labels.json.
    Returns:
        Room name -> floor polygon in metres.
    """
    found = items(labels)
    parts: list[tuple[str, list[Point]]] = []
    for room in structure["rooms"]:
        polygon = [(float(p[0]), float(p[1])) for p in room["profile"]]
        kinds = classify(polygon, found, window_share(polygon, structure.get("holes", [])))
        parts += split(polygon, kinds).items()
    return name_rooms(parts)
