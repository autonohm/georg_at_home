#!/usr/bin/env python3
"""Replay gate (P8): live SLAM maps on a replayed recording -> /proof/p8_replay.json.

- ReplayProbe: listens to /clock, /map and /tf while the recording plays
- readable_span_s: time span of what can really be read from a recording
- main: waits until the clock stops, checks map, map -> odom and the replayed time span
"""

import json
import time
from pathlib import Path

import rclpy
import rosbag2_py
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from tf2_msgs.msg import TFMessage

START_TIMEOUT_S = 180.0  # wall time until the player must have started
STOPPED_AFTER_S = 10.0  # wall time without /clock = the recording is over
MIN_KNOWN_CELLS = 1000  # a map of a few square metres at 5 cm
MIN_SPAN_RATIO = 0.9  # replayed time span / recorded duration
NS_PER_S = 1e9


class ReplayProbe(Node):
    """Collects what the live stack makes of the replay."""

    def __init__(self) -> None:
        """Subscribes /clock, /map (latched) and /tf."""
        super().__init__("replay_probe")
        self.first_clock_s: float | None = None
        self.last_clock_s = 0.0
        self.last_clock_wall = time.time()
        self.map: OccupancyGrid | None = None
        self.map_count = 0
        self.map_odom_count = 0
        latched = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        # the player publishes /clock best effort; a reliable subscription gets nothing
        self.create_subscription(Clock, "/clock", self.on_clock, qos_profile_sensor_data)
        self.create_subscription(OccupancyGrid, "/map", self.on_map, latched)
        self.create_subscription(TFMessage, "/tf", self.on_tf, 100)

    def on_clock(self, message: Clock) -> None:
        """Remembers the replayed time span.

        Args:
            message: Time of the recording.
        """
        now_s = message.clock.sec + message.clock.nanosec / NS_PER_S
        if self.first_clock_s is None:
            self.first_clock_s = now_s
        self.last_clock_s = now_s
        self.last_clock_wall = time.time()

    def on_map(self, message: OccupancyGrid) -> None:
        """Keeps the newest map.

        Args:
            message: Map of the live SLAM.
        """
        self.map = message
        self.map_count += 1

    def on_tf(self, message: TFMessage) -> None:
        """Counts map -> odom, which only the live SLAM publishes.

        Args:
            message: Transforms of the replay and the live stack.
        """
        self.map_odom_count += sum(
            t.header.frame_id.lstrip("/") == "map" and t.child_frame_id.lstrip("/") == "odom"
            for t in message.transforms
        )


def readable_span_s(uri: str) -> float:
    """Time from the first to the last readable message of a recording.

    metadata.yaml is not enough: a snapshot recorder adds a file on shutdown whose messages
    may not be readable (results/2026-12-10/p8_replay_failed).

    Args:
        uri: Recording folder.

    Returns:
        Span of the readable messages [s].
    """
    reader = rosbag2_py.SequentialReader()
    reader.open(
        rosbag2_py.StorageOptions(uri=uri, storage_id="mcap"),
        rosbag2_py.ConverterOptions("cdr", "cdr"),
    )
    stamps = []
    while reader.has_next():
        stamps.append(reader.read_next()[2])
    return (max(stamps) - min(stamps)) / NS_PER_S


def main() -> None:
    """Runs the probe until the recording is over and writes the report.

    Raises:
        SystemExit: 0 if the gate passed, else 1.
    """
    recorded_s = readable_span_s("/source")
    rclpy.init()
    probe = ReplayProbe()
    start = time.time()
    while rclpy.ok():
        rclpy.spin_once(probe, timeout_sec=0.2)
        if probe.first_clock_s is None:
            assert time.time() - start < START_TIMEOUT_S, "the replay never started"
        elif time.time() - probe.last_clock_wall > STOPPED_AFTER_S:
            break
    span_s = probe.last_clock_s - (probe.first_clock_s or 0.0)
    known = sum(cell >= 0 for cell in probe.map.data) if probe.map else 0
    report = {
        "recorded_duration_s": round(recorded_s, 1),
        "replayed_span_s": round(span_s, 1),
        "map_messages": probe.map_count,
        "map_known_cells": known,
        "map_odom_transforms": probe.map_odom_count,
    }
    report["ok"] = (
        known >= MIN_KNOWN_CELLS
        and probe.map_odom_count > 0
        and span_s >= MIN_SPAN_RATIO * recorded_s
    )
    Path("/proof/p8_replay.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
