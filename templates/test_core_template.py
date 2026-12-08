"""Tests for core.choose_hand – run without ROS via pytest.

In a real package the import is: from <ros_package>.core import Hand, choose_hand
"""

import pytest
from core_template import Hand, choose_hand

MAX_REACH_M = 0.6


def test_object_left_uses_left_hand():
    choice = choose_hand(0.3, 0.1, 0.0, MAX_REACH_M)
    assert choice is not None
    assert choice.hand is Hand.LEFT


def test_object_right_uses_right_hand():
    choice = choose_hand(0.3, -0.1, 0.0, MAX_REACH_M)
    assert choice is not None
    assert choice.hand is Hand.RIGHT


def test_object_out_of_reach_returns_none():
    assert choose_hand(1.0, 0.0, 0.0, MAX_REACH_M) is None


def test_distance_is_euclidean():
    choice = choose_hand(0.3, 0.4, 0.0, MAX_REACH_M)
    assert choice is not None
    assert choice.distance_m == pytest.approx(0.5)
