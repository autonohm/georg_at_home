import pytest

from body_kinematics.core_footprint import descendants, footprint

BODY = (-0.30, 0.30, -0.20, 0.20)  # base rectangle in base_footprint [m]


def test_without_arm_points_the_footprint_is_the_body():
    assert footprint([], BODY, margin_m=0.04) == [
        (0.30, 0.20),
        (-0.30, 0.20),
        (-0.30, -0.20),
        (0.30, -0.20),
    ]


def test_arms_beyond_the_body_widen_it_by_the_margin():
    hands = [(0.10, -0.40), (0.35, 0.10), (0.0, 0.0)]
    corners = footprint(hands, BODY, margin_m=0.04)
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    assert (min(xs), max(xs), min(ys), max(ys)) == pytest.approx((-0.30, 0.39, -0.44, 0.20))


def test_corners_run_counter_clockwise():
    corners = footprint([(0.5, 0.5)], BODY, margin_m=0.0)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(corners, corners[1:] + corners[:1])) / 2
    assert area > 0


def test_descendants_follow_the_parents_down_from_the_root():
    parents = {
        "base_link": "base_footprint",
        "root": "pib_waist_link",
        "pib_waist_link": "base_link",
        "elbow": "root",
        "palm": "elbow",
        "laser": "base_link",
        "odom": "map",
    }
    assert sorted(descendants(parents, "pib_waist_link")) == ["elbow", "palm", "root"]
