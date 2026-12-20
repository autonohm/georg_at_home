import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "slam_launch", Path(__file__).with_name("slam.launch.py")
)
slam_launch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(slam_launch)


def test_start_pose_is_the_start_marker_of_the_world(tmp_path):
    world = tmp_path / "Room.yaml"
    world.write_text(
        "objects:\n  Sofa: {type: place, position: [1, 2]}\n"
        "  Start: {type: sim_start, frame: map, position: [3.2, 3.65]}\n",
        encoding="utf-8",
    )
    assert slam_launch.start_pose(str(world)) == (3.2, 3.65)


def test_start_pose_is_the_origin_without_world_or_marker(tmp_path):
    world = tmp_path / "Empty.yaml"
    world.write_text("objects: {}\n", encoding="utf-8")
    assert slam_launch.start_pose(str(world)) == (0.0, 0.0)
    assert slam_launch.start_pose(str(tmp_path / "missing.yaml")) == (0.0, 0.0)
    assert slam_launch.start_pose("") == (0.0, 0.0)
