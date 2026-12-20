import pytest

from sim_worlds import interiorgs_rooms as rooms
from sim_worlds.footprint import _area

LIVING_DINING = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (0.0, 4.0)]


def _label(name: str, x0: float, y0: float, x1: float, y1: float, z1: float = 0.8) -> dict:
    corners = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0.0, z1)]
    return {"label": name, "bounding_box": [{"x": x, "y": y, "z": z} for x, y, z in corners]}


def _items(*labels: dict) -> list[rooms.Item]:
    return rooms.items(list(labels))


def test_items_skip_entries_without_box_and_keep_footprint_and_height():
    found = rooms.items([{"label": "room", "room_box": {}}, _label("sofa", 1, 1, 3, 2, 0.9)])
    assert len(found) == 1
    assert found[0].label == "sofa"
    assert found[0].centre == pytest.approx((2.0, 1.5))
    assert _area(found[0].footprint) == pytest.approx(2.0)
    assert found[0].z == pytest.approx((0.0, 0.9))


def test_bed_room_with_tv_stays_one_bedroom():
    kinds = rooms.classify(
        LIVING_DINING, _items(_label("bed", 1, 1, 3, 3), _label("tv", 8, 1, 9, 1.2)), 0.1
    )
    assert list(kinds) == ["Bedroom"]


def test_toilet_with_shower_is_bathroom_without_is_toilet():
    toilet = _label("toilet", 1, 1, 1.5, 1.6)
    assert list(
        rooms.classify(LIVING_DINING, _items(toilet, _label("shower head", 2, 2, 2.2, 2.2)), 0.0)
    ) == ["Bathroom"]
    assert list(rooms.classify(LIVING_DINING, _items(toilet), 0.0)) == ["Toilet"]


def test_three_chairs_close_together_make_a_dining_room():
    chairs = [_label("chair", x, 1.0, x + 0.4, 1.4) for x in (7.0, 7.6, 8.2)]
    kinds = rooms.classify(LIVING_DINING, _items(_label("sofa", 1, 1, 3, 2), *chairs), 0.1)
    assert set(kinds) == {"LivingRoom", "DiningRoom"}
    assert kinds["DiningRoom"][0] == pytest.approx((7.8, 1.2))


def test_desk_with_two_chairs_is_an_office():
    chairs = [_label("chair", x, 1.0, x + 0.4, 1.4) for x in (1.0, 6.0)]
    assert list(
        rooms.classify(LIVING_DINING, _items(_label("desk", 1, 2, 2, 3), *chairs), 0.1)
    ) == ["Office"]


def test_room_without_furniture_is_balcony_with_many_windows_else_hallway():
    assert list(rooms.classify(LIVING_DINING, [], 0.35)) == ["Balcony"]
    assert list(rooms.classify(LIVING_DINING, [], 0.1)) == ["Hallway"]


def test_window_share_counts_windows_on_the_outline():
    window = {"type": "WINDOW", "profile": [[2, 4.1, 1], [5, 4.1, 1], [5, 4.1, 2], [2, 4.1, 2]]}
    far = {"type": "WINDOW", "profile": [[2, 9, 1], [5, 9, 1], [5, 9, 2], [2, 9, 2]]}
    door = {"type": "DOOR", "profile": [[0, 1, 0], [0, 2, 0], [0, 2, 2], [0, 1, 2]]}
    assert rooms.window_share(LIVING_DINING, [window, far, door]) == pytest.approx(3 / 28)


def test_split_cuts_the_room_halfway_between_the_furniture_groups():
    parts = rooms.split(LIVING_DINING, {"LivingRoom": [(2.0, 2.0)], "DiningRoom": [(8.0, 2.0)]})
    assert _area(parts["LivingRoom"]) == pytest.approx(20.0)
    assert max(x for x, _ in parts["LivingRoom"]) == pytest.approx(5.0)
    assert min(x for x, _ in parts["DiningRoom"]) == pytest.approx(5.0)


def test_split_with_one_kind_keeps_the_room():
    assert rooms.split(LIVING_DINING, {"Kitchen": [(2.0, 2.0)]}) == {"Kitchen": LIVING_DINING}


def test_names_number_rooms_of_a_kind_from_the_largest():
    small = [(0, 0), (1, 0), (1, 1), (0, 1)]
    big = [(0, 0), (3, 0), (3, 3), (0, 3)]
    named = rooms.name_rooms([("Bedroom", small), ("Kitchen", small), ("Bedroom", big)])
    assert named == {"Bedroom": big, "Bedroom_2": small, "Kitchen": small}


def test_room_polygons_split_open_plan_and_name_every_room():
    structure = {
        "rooms": [
            {"profile": [list(p) for p in LIVING_DINING]},
            {"profile": [[0, 4.2], [4, 4.2], [4, 8], [0, 8]]},
        ],
        "holes": [],
    }
    labels = [
        _label("Multi person sofa", 1, 1.5, 3, 2.5),
        _label("dining table", 7, 1, 9, 3),
        _label("bed", 1, 5, 3, 7),
    ]
    named = rooms.room_polygons(structure, labels)
    assert set(named) == {"LivingRoom", "DiningRoom", "Bedroom"}
    assert _area(named["DiningRoom"]) == pytest.approx(20.0)
