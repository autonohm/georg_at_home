"""Check putting, moving and removing objects of the simulated world."""

import pytest

from sim_engine_mujoco.objects import ObjectRequest, furniture, place_object
from sim_worlds.scene_object import SceneObject

MAP = {
    "polygons": [
        {"name": "Wall", "type": "obstacle", "points": [[0, 0], [1, 0], [1, 1]]},
        {
            "name": "DiningRoom_DiningTable",
            "type": "furniture",
            "points": [[1, 1], [3, 1], [3, 2], [1, 2]],
            "top_z_m": 0.75,
        },
        {"name": "LivingRoom_Sofa", "type": "furniture", "points": [[5, 5], [6, 5], [6, 6]]},
    ]
}
BOTTLE = SceneObject("bottle_1", "bottle", 0.0, 0.0, 0.1, (0.07, 0.07, 0.2))


def test_furniture_keeps_only_furniture_with_a_top():
    tops = furniture(MAP)
    assert list(tops) == ["DiningRoom_DiningTable"]
    assert tops["DiningRoom_DiningTable"].top_z == 0.75


def test_an_object_put_on_furniture_stands_on_its_top_beside_the_centre():
    request = ObjectRequest("cup_1", "cup", "DiningRoom_DiningTable", 0.2, -0.1, 0.0)
    cup = place_object([BOTTLE], request, furniture(MAP))[-1]
    assert (cup.name, cup.category) == ("cup_1", "cup")
    assert (cup.x, cup.y) == pytest.approx((2.2, 1.4))
    assert cup.z == pytest.approx(0.75 + cup.size[2] / 2)


def test_an_object_without_furniture_stands_on_the_floor_at_its_position():
    apple = place_object([], ObjectRequest("a", "apple", "", 1.0, 2.0, 0.0), {})[0]
    assert (apple.x, apple.y, apple.z) == pytest.approx((1.0, 2.0, apple.size[2] / 2))


def test_an_object_of_the_same_name_is_moved_and_an_empty_class_removes_it():
    moved = place_object([BOTTLE], ObjectRequest("bottle_1", "bottle", "", 4.0, 4.0, 0.0), {})
    assert [(o.name, o.x) for o in moved] == [("bottle_1", 4.0)]
    assert not place_object(moved, ObjectRequest("bottle_1", "", "", 0.0, 0.0, 0.0), {})


@pytest.mark.parametrize(
    "request_",
    [
        ObjectRequest("", "cup", "", 0.0, 0.0, 0.0),  # no name
        ObjectRequest("cup_1", "cup", "Kitchen_Fridge", 0.0, 0.0, 0.0),  # unknown furniture
        ObjectRequest("cup_9", "", "", 0.0, 0.0, 0.0),  # removing what is not there
    ],
)
def test_requests_that_cannot_be_done_are_refused_with_a_reason(request_):
    with pytest.raises(ValueError, match=r".+"):
        place_object([BOTTLE], request_, furniture(MAP))
