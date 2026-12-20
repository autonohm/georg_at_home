"""Tests for the simulator contract comparison, without ROS."""

from core_contract import Endpoint, endpoint_breaks, sample_breaks

ENGINE = {"engine"}
SCAN = {
    "name": "lidar1/scan",
    "kind": "publisher",
    "type": "sensor_msgs/msg/LaserScan",
    "reliability": "reliable",
    "frame": "laser1_frame",
    "rate_hz": 15.0,
}
CONTRACT = {
    "provides": [
        SCAN,
        {"name": "sim/reset", "kind": "action", "type": "georg_sim_msgs/action/ResetSim"},
    ],
    "forbidden": [
        {"name": "merged_scan", "kind": "publisher"},
        {"name": "pib/pose", "kind": "action"},
    ],
}
GOOD = [
    Endpoint("lidar1/scan", "publisher", "sensor_msgs/msg/LaserScan", "engine", "reliable"),
    Endpoint("sim/reset", "action", "georg_sim_msgs/action/ResetSim", "engine"),
]


def test_engine_that_meets_the_contract_has_no_breaks():
    assert not endpoint_breaks(CONTRACT, GOOD, ENGINE)


def test_missing_interface_is_a_break():
    breaks = endpoint_breaks(CONTRACT, GOOD[1:], ENGINE)
    assert breaks == ["lidar1/scan: no publisher from the engine"]


def test_interface_of_another_node_does_not_count():
    other = [Endpoint("lidar1/scan", "publisher", "sensor_msgs/msg/LaserScan", "sick", "reliable")]
    assert "lidar1/scan: no publisher from the engine" in endpoint_breaks(
        CONTRACT, other + GOOD[1:], ENGINE
    )


def test_wrong_type_is_a_break():
    wrong = [
        Endpoint("lidar1/scan", "publisher", "sensor_msgs/msg/PointCloud2", "engine", "reliable")
    ]
    assert endpoint_breaks(CONTRACT, wrong + GOOD[1:], ENGINE) == [
        "lidar1/scan: type sensor_msgs/msg/PointCloud2, expected sensor_msgs/msg/LaserScan"
    ]


def test_wrong_reliability_is_a_break():
    best_effort = [
        Endpoint("lidar1/scan", "publisher", "sensor_msgs/msg/LaserScan", "engine", "best_effort")
    ]
    assert endpoint_breaks(CONTRACT, best_effort + GOOD[1:], ENGINE) == [
        "lidar1/scan: reliability best_effort, expected reliable"
    ]


def test_forbidden_interface_from_the_engine_is_a_break():
    merged = Endpoint(
        "merged_scan", "publisher", "sensor_msgs/msg/LaserScan", "engine", "best_effort"
    )
    pose = Endpoint("pib/pose", "action", "georg_gesture_msgs/action/PibPose", "engine")
    assert endpoint_breaks(CONTRACT, [*GOOD, merged, pose], ENGINE) == [
        "merged_scan: publisher must not come from the engine",
        "pib/pose: action must not come from the engine",
    ]


def test_forbidden_interface_from_another_node_is_fine():
    merger = Endpoint("merged_scan", "publisher", "sensor_msgs/msg/LaserScan", "merger", "reliable")
    assert not endpoint_breaks(CONTRACT, [*GOOD, merger], ENGINE)


def test_sample_with_right_frame_and_rate_has_no_breaks():
    assert not sample_breaks(SCAN, "laser1_frame", 13.0)


def test_wrong_frame_is_a_break():
    assert sample_breaks(SCAN, "laser", 15.0) == ["lidar1/scan: frame laser, expected laser1_frame"]


def test_rate_more_than_20_percent_off_is_a_break():
    assert sample_breaks(SCAN, "laser1_frame", 11.9) == [
        "lidar1/scan: 11.9 Hz, expected 15.0 Hz ± 20 %"
    ]


def test_no_message_is_a_break():
    assert sample_breaks(SCAN, None, None) == ["lidar1/scan: no message"]


def test_row_without_frame_and_rate_only_needs_a_message():
    clock = {"name": "clock", "kind": "publisher", "type": "rosgraph_msgs/msg/Clock"}
    assert not sample_breaks(clock, None, 100.0)


def test_wrong_durability_is_a_break():
    row = {
        "name": "sim/world",
        "kind": "publisher",
        "type": "std_msgs/msg/String",
        "durability": "transient_local",
    }
    volatile = [
        Endpoint("sim/world", "publisher", "std_msgs/msg/String", "engine", "reliable", "volatile")
    ]
    assert endpoint_breaks({"provides": [row], "forbidden": []}, volatile, ENGINE) == [
        "sim/world: durability volatile, expected transient_local"
    ]
