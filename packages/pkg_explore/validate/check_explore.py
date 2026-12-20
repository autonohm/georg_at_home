#!/usr/bin/env python3
"""Measure exploration on the same simulated Arena for both candidates.

- ExploreProbe: observes the map, costmap, ground truth and completion.
- sample: collects coverage over time using the simulation clock.
- main: waits for readiness, runs the probe and writes the result.
"""

import argparse
import json
from pathlib import Path

import rclpy
from explore_lite_msgs.msg import ExploreStatus
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Empty

from core import CELL_M, Point, Track, coverage, path_length_m, reachable_cells, stuck_s
from sim_worlds.world import World

SAMPLE_S = 10.0
PLATEAU_S = 120.0
PLATEAU_GAIN = 0.01
MIN_COVERAGE = 0.9
PROOF = Path("/proof")


class ExploreProbe(Node):
    """Collect map coverage and true motion during exploration."""

    def __init__(self) -> None:
        super().__init__(
            "explore_probe", parameter_overrides=[Parameter("use_sim_time", value=True)]
        )
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.maps: dict[str, OccupancyGrid] = {}
        self.track: Track = []
        self.completed_at: float | None = None
        self.create_subscription(OccupancyGrid, "map", self.on_map, latched)
        self.create_subscription(OccupancyGrid, "global_costmap/costmap", self.on_costmap, latched)
        self.create_subscription(Odometry, "sim/ground_truth", self.on_truth, 10)
        self.create_subscription(Empty, "exploration_complete", self.on_complete, 10)
        self.create_subscription(ExploreStatus, "explore/status", self.on_lite_status, latched)

    def on_map(self, msg: OccupancyGrid) -> None:
        """Store the latest SLAM map.

        Args:
            msg: Occupancy map in the map frame.
        """
        self.maps["map"] = msg

    def on_costmap(self, msg: OccupancyGrid) -> None:
        """Store the latest global costmap.

        Args:
            msg: Global costmap in the map frame.
        """
        self.maps["costmap"] = msg

    def on_truth(self, msg: Odometry) -> None:
        """Append a ground-truth position to the track.

        Args:
            msg: Simulator odometry in the map frame.
        """
        position = msg.pose.pose.position
        self.track.append((self.now_s(), position.x, position.y))

    def on_complete(self, msg: Empty | None) -> None:
        """Record when exploration finished.

        Args:
            msg: Completion notification, if sent by the frontier explorer.
        """
        self.completed_at = self.completed_at or self.now_s()

    def on_lite_status(self, msg: ExploreStatus) -> None:
        """Check whether explore_lite finished.

        Args:
            msg: Explorer status update.
        """
        if msg.status == ExploreStatus.EXPLORATION_COMPLETE:
            self.on_complete(None)

    def now_s(self) -> float:
        """Return the simulation clock in seconds."""
        return self.get_clock().now().nanoseconds / 1e9

    def measure_coverage(self, cells: list[Point], layer: str) -> float:
        """Measure coverage of one map layer.

        Args:
            cells: Connected cell centres in metres.
            layer: SLAM map or global costmap.

        Returns:
            Fraction of connected cells classified by the layer.
        """
        grid = self.maps[layer]
        info = grid.info
        origin = info.origin.position
        return coverage(
            cells, (origin.x, origin.y), info.resolution, (info.width, info.height), grid.data
        )


def sample(probe: ExploreProbe, cells: list[Point], limit_s: float) -> dict:
    """Sample until the time limit, completion or a coverage plateau.

    Args:
        probe: Node to spin while observing exploration.
        cells: Connected cell centres in metres.
        limit_s: Maximum duration in simulation seconds.

    Returns:
        Coverage series and run metrics.
    """
    start = probe.now_s()
    samples = [(0.0, probe.measure_coverage(cells, "map"))]
    costmap_start = probe.measure_coverage(cells, "costmap")
    while True:
        rclpy.spin_once(probe, timeout_sec=0.1)
        elapsed = probe.now_s() - start
        finished = probe.completed_at is not None and probe.now_s() >= probe.completed_at + SAMPLE_S
        if elapsed < limit_s and not finished and elapsed < samples[-1][0] + SAMPLE_S:
            continue
        samples.append((elapsed, probe.measure_coverage(cells, "map")))
        recent = [value for stamp, value in samples if stamp >= elapsed - PLATEAU_S - SAMPLE_S]
        if (
            finished
            or elapsed >= limit_s
            or (elapsed >= PLATEAU_S and max(recent) - recent[0] < PLATEAU_GAIN)
        ):
            break
    return _result(probe, cells, samples, start, costmap_start)


def _result(
    probe: ExploreProbe, cells: list[Point], samples: list, start: float, costmap_start: float
) -> dict:
    track = [point for point in probe.track if point[0] >= start]
    end = probe.completed_at if probe.completed_at is not None else probe.now_s()
    first_90 = next((round(t, 1) for t, value in samples if value >= MIN_COVERAGE), None)
    return {
        "reachable_m2": round(len(cells) * CELL_M**2, 1),
        "coverage": round(samples[-1][1], 3),
        "costmap_start": round(costmap_start, 3),
        "costmap_end": round(probe.measure_coverage(cells, "costmap"), 3),
        "time_to_90_s": first_90,
        "completed_s": round(end - start, 1) if probe.completed_at is not None else None,
        "path_m": round(path_length_m(track), 1),
        "stuck_s": stuck_s(track, end),
        "samples": [(round(t, 1), round(value, 3)) for t, value in samples],
        "ok": samples[-1][1] >= MIN_COVERAGE,
    }


def main() -> None:
    """Wait for the maps and motion feedback, then write the gate result.

    Raises:
        SystemExit: Exit with 1 if the required coverage was not reached.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--explorer", choices=("frontier", "lite"), required=True)
    parser.add_argument("--world", default="/maps/Arena.yaml")
    parser.add_argument("--limit-s", type=float, default=600.0)
    args = parser.parse_args()
    rclpy.init()
    probe = ExploreProbe()
    while not probe.track or len(probe.maps) < 2 or not probe.now_s():
        rclpy.spin_once(probe, timeout_sec=1.0)
    world = World.from_yaml(args.world)
    cells = reachable_cells(probe.track[-1][1:], world.is_free, world.raycast)
    (PROOF / "probe.ready").touch()
    while not (PROOF / "start").exists():
        rclpy.spin_once(probe, timeout_sec=0.1)
    result = {"explorer": args.explorer} | sample(probe, cells, args.limit_s)
    (PROOF / "explore.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    probe.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
