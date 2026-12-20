import math

import pytest

from sim_worlds.pose import yaw_of


def test_yaw_of_a_quaternion_about_z():
    half = math.pi / 4  # yaw 90 degrees
    assert yaw_of(0.0, 0.0, math.sin(half), math.cos(half)) == pytest.approx(math.pi / 2)
    assert yaw_of(0.0, 0.0, 0.0, 1.0) == pytest.approx(0.0)
