import numpy as np
import pytest

from sim_worlds import interiorgs, interiorgs_grid


def test_obstacles_map_image_pixels_to_metres_like_the_dataset():
    occupancy = np.full((4, 5), 255, dtype=np.uint8)
    occupancy[1, 0] = 0  # row = y up from lower, column = x down from upper
    meta = {"scale": 0.5, "upper": [2.5, 2.0, 1.0], "lower": [0.0, 0.0, 0.1]}
    assert interiorgs_grid.obstacles(occupancy, meta) == [
        [(2.0, 0.5), (2.5, 0.5), (2.5, 1.0), (2.0, 1.0)]
    ]


def test_swing_doors_are_cut_free_to_their_full_width():
    occupancy = np.full((20, 40), 255, dtype=np.uint8)
    occupancy[9:11, :] = 0  # a wall along y = 1.0 m, 0.1 m thick
    meta = {"scale": 0.05, "upper": [2.0, 1.0, 1.0], "lower": [0.0, 0.5, 0.1]}
    swing = {
        "type": "DOOR",
        "thickness": 0.1,
        "profile": [[0.4, 1.0, 0], [1.2, 1.0, 0], [1.2, 1.0, 2], [0.4, 1.0, 2]],
    }
    cut = interiorgs_grid.carve_doors(occupancy, meta, [swing])
    columns = np.flatnonzero(cut[9] == interiorgs_grid.FREE)  # x = upper - (column + 0.5) * scale
    assert 2.0 - (columns.max() + 0.5) * 0.05 == pytest.approx(0.425)
    assert 2.0 - (columns.min() + 0.5) * 0.05 == pytest.approx(1.175)


def test_sliding_doors_are_opened_only_in_the_wall_their_panels_run_in():
    occupancy = np.full((40, 40), 255, dtype=np.uint8)
    occupancy[19:21, :] = 0  # a wall along y = 1.0 m with the panels in it
    occupancy[30, 10] = 0  # a chair 0.5 m in front of the door
    meta = {"scale": 0.05, "upper": [2.0, 0.0, 1.0], "lower": [0.0, 0.0, 0.1]}
    sliding = {
        "type": "DOOR",
        "thickness": 0.1,
        "profile": [[0.2, 1.0, 0], [1.8, 1.0, 0], [1.8, 1.0, 2], [0.2, 1.0, 2]],
    }
    cut = interiorgs_grid.carve_doors(occupancy, meta, [sliding])
    assert (cut[19:21, 5:35] == interiorgs_grid.FREE).all()  # x 0.25 to 1.75 m open
    assert cut[30, 10] == 0


def test_a_half_open_door_leaf_is_cut_away_the_wall_next_to_the_door_stays():
    occupancy = np.full((40, 40), 255, dtype=np.uint8)
    occupancy[19:21, :] = 0  # a wall along y = 1.0 m
    meta = {"scale": 0.05, "upper": [2.0, 0.0, 1.0], "lower": [0.0, 0.0, 0.1]}
    for step in range(12):  # leaf from the hinge at (0.4, 1.0) about 60 degrees into the room
        x, y = 0.4 + step * 0.03, 1.0 + step * 0.055
        occupancy[int(y / 0.05), int((2.0 - x) / 0.05)] = 0
    door = {
        "type": "DOOR",
        "thickness": 0.1,
        "profile": [[0.4, 1.0, 0], [1.2, 1.0, 0], [1.2, 1.0, 2], [0.4, 1.0, 2]],
    }
    cut = interiorgs_grid.carve_doors(occupancy, meta, [door])
    assert (cut[21:, 16:32] == interiorgs_grid.FREE).all()  # swing area: y > 1.05, x 0.4 to 1.2
    assert cut[19, int((2.0 - 1.5) / 0.05)] == 0  # wall at x = 1.5 m


def _wall_with_gap(gap_px: int) -> tuple[np.ndarray, dict]:
    occupancy = np.full((40, 40), 255, dtype=np.uint8)
    occupancy[19:21, :] = 0  # wall along y = 1.0 m
    occupancy[19:21, 14 : 14 + gap_px] = 255
    return occupancy, {"scale": 0.05, "upper": [2.0, 2.0, 1.0], "lower": [0.0, 0.0, 0.1]}


def test_reach_passes_a_gap_only_with_a_small_enough_radius():
    occupancy, meta = _wall_with_gap(12)  # 0.6 m
    small = interiorgs_grid.reach_map(occupancy, meta, (1.0, 0.4), 0.25)
    assert interiorgs_grid.in_reach(small, meta, (1.0, 1.6))
    large = interiorgs_grid.reach_map(occupancy, meta, (1.0, 0.4), 0.35)
    assert interiorgs_grid.in_reach(large, meta, (1.0, 0.6))
    assert not interiorgs_grid.in_reach(large, meta, (1.0, 1.6))


def test_points_outside_the_image_are_out_of_reach():
    occupancy, meta = _wall_with_gap(12)
    reach = interiorgs_grid.reach_map(occupancy, meta, (1.0, 0.4), 0.25)
    assert not interiorgs_grid.in_reach(reach, meta, (5.0, 0.4))


@pytest.mark.parametrize(("gap_px", "passable"), [(14, False), (16, True)])
def test_georg_passes_a_door_of_0_8_m_but_not_a_gap_of_0_7_m(gap_px, passable):
    # measured in the 0744 sim: Nav2 drives through 0.8 m doors and stalls in a 0.7 m gap
    occupancy, meta = _wall_with_gap(gap_px)
    reach = interiorgs_grid.reach_map(occupancy, meta, (1.0, 0.4), interiorgs.DOOR_RADIUS_M)
    assert interiorgs_grid.in_reach(reach, meta, (1.0, 1.6)) is passable
