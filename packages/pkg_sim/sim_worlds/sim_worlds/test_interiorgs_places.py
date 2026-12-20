from sim_worlds import interiorgs_places
from sim_worlds.interiorgs_rooms import items
from sim_worlds.world import World, _dist_point_segment, _edges, _inside

ROOM = [(0.0, 0.0), (6.0, 0.0), (6.0, 4.0), (0.0, 4.0)]


def _label(name: str, x0: float, y0: float, x1: float, y1: float) -> dict:
    corners = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0.0, 0.8)]
    return {"label": name, "bounding_box": [{"x": x, "y": y, "z": z} for x, y, z in corners]}


def _distance(point, polygon) -> float:
    return min(_dist_point_segment(point, e) for e in _edges(polygon))


def test_room_place_is_the_free_spot_nearest_the_centre_that_georg_reaches():
    world = World(ROOM, [], [], {})
    assert interiorgs_places.room_places({"Hallway": ROOM}, world, lambda _: True)["Hallway"] == (
        3.0,
        2.0,
    )
    spot = interiorgs_places.room_places({"Hallway": ROOM}, world, lambda p: p[0] >= 4.0)["Hallway"]
    assert spot == (4.0, 2.0)
    assert not interiorgs_places.room_places({"Hallway": ROOM}, world, lambda _: False)


def test_a_room_place_leaves_room_for_georg_to_turn_on_the_spot():
    # measured in the 0744 sim: Nav2 could not turn Georg round in the 1.0 m wide bathroom
    def place(width: float) -> dict:
        room = [(0.0, 0.0), (4.0, 0.0), (4.0, width), (0.0, width)]
        return interiorgs_places.room_places({"Bathroom": room}, World(room, [], [], {}), bool)

    assert not place(1.0)
    assert place(1.2)


def test_furniture_place_stands_free_in_front_of_the_furniture():
    sofa = _label("Multi person sofa", 1.0, 3.0, 3.0, 3.8)
    found = items([sofa])
    world = World(ROOM, [found[0].footprint], [], {})
    places, polygons = interiorgs_places.furniture_places(
        found, {"LivingRoom": ROOM}, world, lambda _: True
    )
    spot = places["LivingRoom_Sofa"]
    assert polygons["LivingRoom_Sofa"] == found[0].footprint
    assert _inside(spot, ROOM) and not _inside(spot, found[0].footprint)
    assert (
        interiorgs_places.CLEARANCE_M
        < _distance(spot, found[0].footprint)
        <= interiorgs_places.REACH_M
    )
    assert world.is_free(spot, interiorgs_places.CLEARANCE_M)


def test_furniture_without_a_free_spot_is_left_out():
    found = items([_label("bed", 0.1, 0.1, 5.9, 3.9)])
    world = World(ROOM, [found[0].footprint], [], {})
    assert interiorgs_places.furniture_places(found, {"Bedroom": ROOM}, world, lambda _: True) == (
        {},
        {},
    )


def test_free_spot_ignores_reach_and_avoids_furniture():
    sofa = items([_label("sofa", 2.5, 1.5, 3.5, 2.5)])[0]
    spot = interiorgs_places.free_spot(ROOM, World(ROOM, [sofa.footprint], [], {}))
    assert _distance(spot, sofa.footprint) > interiorgs_places.CLEARANCE_M


def test_furniture_top_is_the_top_of_its_box_or_a_table_height_when_derived():
    table = items([_label("dining table", 1.0, 1.0, 2.0, 2.0)])
    assert interiorgs_places.furniture_top(table[0].footprint, table) == 0.8
    between_chairs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
    assert interiorgs_places.furniture_top(between_chairs, table) == interiorgs_places.TABLE_TOP_M
