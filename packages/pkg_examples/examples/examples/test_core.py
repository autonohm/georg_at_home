"""Tests for core – run without ROS via pytest."""

import pytest

from examples.core import Hand, choose_hand, countdown, is_valid_start

MAX_REACH_M = 0.6
MAX_START = 10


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


def test_countdown_counts_from_start_to_one():
    assert countdown(3) == [3, 2, 1]


def test_countdown_from_zero_is_empty():
    assert not countdown(0)


@pytest.mark.parametrize(
    ("start", "valid"), [(-1, False), (0, False), (1, True), (10, True), (11, False)]
)
def test_is_valid_start(start, valid):
    assert is_valid_start(start, MAX_START) is valid
