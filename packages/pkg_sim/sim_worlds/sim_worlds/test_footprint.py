import numpy as np
import pytest

from sim_worlds import footprint


def box(center, size):
    """Corner vertices of an axis-aligned box."""
    c, h = np.asarray(center, float), np.asarray(size, float) / 2
    signs = np.array([(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    return c + signs * h


def test_convex_hull_drops_inner_points_and_runs_counter_clockwise():
    hull = footprint.convex_hull([(0, 0), (2, 0), (1, 1), (2, 2), (0, 2), (1, 0)])
    assert hull == [(0, 0), (2, 0), (2, 2), (0, 2)]


def test_footprints_keep_only_geoms_in_the_height_band():
    leg = box((1.0, 1.0, 0.35), (0.05, 0.05, 0.7))
    table_top = box((1.2, 1.2, 0.73), (1.0, 0.6, 0.04))
    floor = box((3.0, 3.0, -0.05), (6.0, 6.0, 0.1))
    polygons = footprint.footprints([leg, table_top, floor], band=(0.05, 0.5), min_area_m2=1e-4)
    assert len(polygons) == 1
    xs = sorted(x for x, _ in polygons[0])
    assert xs[0] == pytest.approx(0.975) and xs[-1] == pytest.approx(1.025)


def test_footprints_inside_a_bigger_one_are_dropped():
    table_top = box((1.2, 1.2, 0.73), (1.0, 0.6, 0.04))
    cup = box((1.0, 1.1, 0.8), (0.08, 0.08, 0.1))
    chair = box((2.2, 1.2, 0.45), (0.4, 0.4, 0.9))
    polygons = footprint.footprints([cup, table_top, chair], band=(0.05, 1.0), min_area_m2=1e-4)
    assert len(polygons) == 2
    assert sorted(round(max(x for x, _ in p), 2) for p in polygons) == [1.7, 2.4]


def test_footprints_skip_slivers():
    sliver = box((1.0, 1.0, 0.3), (0.001, 0.001, 0.4))
    assert not footprint.footprints([sliver], band=(0.05, 0.5), min_area_m2=1e-4)


def test_bounds_give_centre_and_size():
    centre, size = footprint.bounds(
        [box((1, 2, 0.5), (0.2, 0.4, 1.0)), box((1.5, 2, 0.5), (0.2, 0.4, 1.0))]
    )
    assert centre == pytest.approx((1.25, 2.0, 0.5))
    assert size == pytest.approx((0.7, 0.4, 1.0))


def test_nearest_parts_cut_a_polygon_halfway_between_the_centres():
    square = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (0.0, 4.0)]
    parts = footprint.nearest_parts(square, {"a": (2.0, 2.0), "b": (8.0, 2.0)})
    assert min(x for x, _ in parts["a"]) == pytest.approx(0.0)
    assert max(x for x, _ in parts["a"]) == pytest.approx(5.0)
    assert min(x for x, _ in parts["b"]) == pytest.approx(5.0)
