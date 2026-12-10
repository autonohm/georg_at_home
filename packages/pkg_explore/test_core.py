"""Check the metrics used for the exploration comparison."""

import math

from core import coverage, path_length_m, reachable_cells, stuck_s


def test_coverage_excludes_cells_just_outside_the_map():
    cells = [(-0.02, 0.05), (0.05, 0.05), (0.15, 0.05)]
    assert coverage(cells, (0.0, 0.0), 0.1, (2, 1), [0, -1]) == 1 / 3


def test_reachable_cells_cannot_cross_a_thin_wall():
    def is_free(point):
        return point in {(0.0, 0.0), (0.1, 0.0), (0.2, 0.0)}

    def raycast(origin, angle, _limit):
        return 0.05 if origin == (0.1, 0.0) and angle == 0.0 else math.inf

    assert set(reachable_cells((0.0, 0.0), is_free, raycast)) == {(0.0, 0.0), (0.1, 0.0)}


def test_path_length_follows_the_route():
    assert path_length_m([(0.0, 0.0, 0.0), (2.0, 3.0, 0.0), (5.0, 3.0, 4.0)]) == 7.0


def test_stuck_time_ends_at_completion():
    track = [(0.0, 0.0, 0.0), (30.0, 0.0, 0.0), (60.0, 0.0, 0.0)]
    assert stuck_s(track, 59.0) == 30.0
