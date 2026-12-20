from sim_worlds.reach import reachable
from sim_worlds.world import World


def test_reachable_needs_a_gap_wider_than_the_robot():
    box = [(0.0, 0.0), (6.0, 0.0), (6.0, 3.0), (0.0, 3.0)]
    # wall across the middle with a 0.8 m door between y = 1.1 and 1.9
    wall = [[(3.0, 0.0), (3.0, 1.1)], [(3.0, 1.9), (3.0, 3.0)]]
    world = World(box, [], wall, {})
    goals = {"near": (1.0, 1.5), "behind_door": (5.0, 1.5)}
    assert reachable(world, (0.5, 1.5), goals, 0.3) == {"near": True, "behind_door": True}
    assert reachable(world, (0.5, 1.5), goals, 0.45) == {"near": True, "behind_door": False}
