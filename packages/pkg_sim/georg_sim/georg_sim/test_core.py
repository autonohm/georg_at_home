"""Check the simulator's body-frame motion, collisions, and command expiry."""

import math

import pytest

from georg_sim.core import CommandBuffer, PlanarBase, Pose, yaw_of
from georg_sim.world import World


def test_body_velocity_rotates_with_robot_and_wall_stops_translation():
    world = World([(0, 0), (3, 0), (3, 3), (0, 3)], [], [], {})
    base = PlanarBase(world, Pose(1, 1, math.pi / 2), 0.2)
    assert base.step((1.0, 0.0, 0.0), 1.0) == (1.0, 0.0, 0.0)
    assert base.pose == pytest.approx((1, 2, math.pi / 2))
    assert base.step((1.0, 0.0, 1.0), 1.0) == (0.0, 0.0, 1.0)
    assert base.pose == pytest.approx((1, 2, math.pi / 2 + 1))


def test_delayed_commands_expire_and_reset_discards_pending_commands():
    buffer = CommandBuffer(latency=0.25, timeout=0.5)
    moving = (0.4, -0.2, 0.8)
    buffer.push(1.0, moving)
    assert buffer.at(1.2) == (0, 0, 0)
    assert buffer.at(1.25) == moving
    assert buffer.at(1.75) == moving
    assert buffer.at(1.76) == (0, 0, 0)
    buffer.push(2.0, moving)
    buffer.clear()
    assert buffer.at(2.25) == (0, 0, 0)


def test_lidar_uses_sensor_origin_and_world_bearing():
    world = World([(0, 0), (3, 0), (3, 3), (0, 3)], [], [], {})
    base = PlanarBase(world, Pose(0.5, 0.5, 0.0), 0.2)
    assert base.rays((1, 2), [0, math.pi / 2], 3.0) == pytest.approx([2, 1])


def test_place_puts_the_base_only_on_free_floor():
    world = World([(0, 0), (3, 0), (3, 3), (0, 3)], [], [], {})
    base = PlanarBase(world, Pose(1.0, 1.0, 0.0), 0.2)
    assert base.place(Pose(2.0, 2.5, 1.0))
    assert base.pose == Pose(2.0, 2.5, 1.0)
    assert not base.place(Pose(2.9, 1.0, 0.0))  # the footprint would stick into the wall
    assert base.pose == Pose(2.0, 2.5, 1.0)


def test_yaw_of_a_quaternion_about_z():
    half = math.pi / 4  # yaw 90 degrees
    assert yaw_of(0.0, 0.0, math.sin(half), math.cos(half)) == pytest.approx(math.pi / 2)
    assert yaw_of(0.0, 0.0, 0.0, 1.0) == pytest.approx(0.0)
