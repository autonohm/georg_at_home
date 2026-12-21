import numpy as np
import pytest

from sim_cameras.object_splats import cut_splat, patch_footprint

TOP_Z = 0.75
CUP = (np.array([0.45, 0.45, TOP_Z]), np.array([0.55, 0.55, TOP_Z + 0.1]))  # box on the table


def _cup_on_table():
    """Table top gaussians on a 1 cm grid with the hole the cup hides, then the cup's own."""
    grid = np.stack(np.meshgrid(np.arange(0, 1, 0.01), np.arange(0, 1, 0.01)), -1).reshape(-1, 2)
    hidden = np.all((grid > 0.455) & (grid < 0.545), axis=1)
    table = np.column_stack((grid[~hidden], np.full((~hidden).sum(), TOP_Z)))
    cup = np.random.default_rng(1).uniform(CUP[0] + [0.01, 0.01, 0.006], CUP[1] - 0.01, (300, 3))
    return np.vstack((table, cup)), len(table)


def test_the_cup_is_cut_out_and_the_table_top_stays_in_the_background():
    xyz, tables = _cup_on_table()
    background, objects = cut_splat(xyz, {"cup_1": CUP}, 0.02)
    assert sorted(objects["cup_1"]) == list(range(tables, len(xyz)))  # all of the cup, only it
    assert sorted(background) == list(range(tables))  # the table top under its rim too


def test_a_gaussian_in_two_boxes_belongs_to_the_smaller_one():
    vase = (np.array([0.0, 0.0, 0.0]), np.array([0.2, 0.2, 0.3]))
    ornament = (np.array([0.05, 0.05, 0.1]), np.array([0.1, 0.1, 0.15]))
    xyz = np.array([[0.07, 0.07, 0.12], [0.15, 0.15, 0.2]])
    _, objects = cut_splat(xyz, {"vase_1": vase, "ornament_1": ornament}, 0.0)
    assert list(objects["ornament_1"]) == [0] and list(objects["vase_1"]) == [1]


def test_the_patch_covers_the_footprint_with_copies_of_the_table_top():
    xyz, tables = _cup_on_table()
    background, _ = cut_splat(xyz, {"cup_1": CUP}, 0.02)
    sources, positions = patch_footprint(xyz, background, CUP, 0.02, np.random.default_rng(0))
    assert set(sources) <= set(range(tables))
    assert np.all(positions[:, 2] == pytest.approx(TOP_Z))
    inside = np.all((positions[:, :2] >= 0.43) & (positions[:, :2] <= 0.57), axis=1)
    assert inside.all()
    assert len(positions) == pytest.approx(0.14 * 0.14 / 0.01**2, rel=0.15)  # table density
