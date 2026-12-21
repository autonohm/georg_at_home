from xml.etree import ElementTree

from sim_worlds.mjcf import build_mjcf, world_mjcf
from sim_worlds.world import World


def test_one_wall_box_per_segment_and_none_for_a_zero_length_segment():
    segments = [((0.0, 0.0), (2.0, 0.0)), ((1.0, 1.0), (1.0, 1.0))]
    xml = build_mjcf(World([], [], [], {}), (0.5, -0.5, 1.0), segments=segments)
    root = ElementTree.fromstring(xml)
    walls = [g for g in root.iter("geom") if g.get("name", "").startswith("wall")]
    assert [w.get("name") for w in walls] == ["wall0"]
    assert walls[0].get("size").split()[0] == "1.0000"
    assert root.find("keyframe/key").get("qpos") == "0.5 -0.5 1.0"


def test_world_without_robot_has_walls_and_no_joints():
    segments = [((0.0, 0.0), (2.0, 0.0))]
    root = ElementTree.fromstring(world_mjcf(World([], [], [], {}), segments=segments))
    assert len(root.findall("worldbody/geom[@type='box']")) == 1
    assert root.find(".//joint") is None and root.find("actuator") is None
