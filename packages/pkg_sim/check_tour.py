#!/usr/bin/env python3
"""Drive Georg through named places of a world with Nav2 and check the true end poses.

- Tour: sends one NavigateToPose goal per place and records the result
- tour_poses: goal poses facing the direction of travel
- end_error_m: distance between goal and true pose from sim/ground_truth
"""

import argparse
import json
import math
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import PoseStamped
from lifecycle_msgs.srv import GetState
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from nav_msgs.msg import Odometry

MAX_END_ERROR_M = 0.3  # Nav2 goal tolerance 0.25 m plus margin
REPLY_TIMEOUT_S = 5.0  # a lost get_state reply is asked again after this


class Tour(BasicNavigator):
    """Navigator that also follows the simulator's true pose."""

    def __init__(self) -> None:
        super().__init__("arena_tour")
        self.truth: tuple[float, float] | None = None
        self.create_subscription(Odometry, "sim/ground_truth", self.on_ground_truth, 10)

    def on_ground_truth(self, message: Odometry) -> None:
        """Store the latest true position.

        Args:
            message: Simulated true odometry in the world frame.
        """
        self.truth = (message.pose.pose.position.x, message.pose.pose.position.y)

    def wait_active(self, nodes: list[str]) -> None:
        """Wait until lifecycle nodes are active, asking again when a reply is lost.

        BasicNavigator.waitUntilNav2Active waits forever for one reply (p4_arena_2 hung).

        Args:
            nodes: Lifecycle node names, e.g. ``slam_toolbox`` and ``bt_navigator``.
        """
        for node in nodes:
            client = self.create_client(GetState, f"{node}/get_state")
            state = ""
            while state != "active":
                future = client.call_async(GetState.Request())
                rclpy.spin_until_future_complete(self, future, timeout_sec=REPLY_TIMEOUT_S)
                if not future.done():
                    client.remove_pending_request(future)
                    self.get_logger().warning(f"no reply from {node}/get_state, asking again")
                    continue
                state = future.result().current_state.label
                rclpy.spin_once(self, timeout_sec=1.0)  # ask about once a second
            self.destroy_client(client)
        self.get_logger().info(f"active: {', '.join(nodes)}")

    def visit(self, name: str, goal: tuple[float, float, float], timeout_s: float) -> dict:
        """Drive to one goal and describe the outcome.

        Args:
            name: Place name from the world file.
            goal: Goal x, y in metres and yaw in radians in the map frame.
            timeout_s: Time after which the goal is canceled, in seconds.

        Returns:
            Place, result, duration and end error.
        """
        start = self.get_clock().now()
        self.goToPose(self._pose(goal))
        while not self.isTaskComplete():
            if (self.get_clock().now() - start).nanoseconds * 1e-9 > timeout_s:
                self.cancelTask()
        duration_s = (self.get_clock().now() - start).nanoseconds * 1e-9
        rclpy.spin_once(self, timeout_sec=0.2)
        error = end_error_m(goal, self.truth)
        result = self.getResult()
        return {
            "place": name,
            "goal": list(goal),
            "result": result.name,
            "duration_s": round(duration_s, 2),
            "end_error_m": None if error is None else round(error, 3),
            "ok": result == TaskResult.SUCCEEDED and error is not None and error < MAX_END_ERROR_M,
        }

    def _pose(self, goal: tuple[float, float, float]) -> PoseStamped:
        pose = PoseStamped()
        pose.header.frame_id = "map"
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x, pose.pose.position.y = goal[:2]
        pose.pose.orientation.z = math.sin(goal[2] / 2)
        pose.pose.orientation.w = math.cos(goal[2] / 2)
        return pose


def tour_poses(world_file: Path, names: list[str]) -> list[tuple[float, float, float]]:
    """Look up places and face each goal in the direction of travel.

    Args:
        world_file: World YAML with ``objects`` of type ``place`` and one ``sim_start``.
        names: Place names in tour order.

    Returns:
        Goal x, y in metres and yaw in radians, one per name.
    """
    objects = yaml.safe_load(world_file.read_text(encoding="utf-8"))["objects"]
    start = next(o["position"][:2] for o in objects.values() if o["type"] == "sim_start")
    points = [start] + [objects[name]["position"][:2] for name in names]
    return [(b[0], b[1], math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(points, points[1:])]


def end_error_m(
    goal: tuple[float, float, float], truth: tuple[float, float] | None
) -> float | None:
    """Distance between goal and true position.

    Args:
        goal: Goal x, y in metres (yaw ignored).
        truth: True x, y in metres, None if never received.

    Returns:
        Distance in metres, None without a true position.
    """
    if truth is None:
        return None
    return math.dist(goal[:2], truth)


def main() -> None:
    """Run the tour and write the result JSON; exit code 1 if any place failed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world_file", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("places", nargs="+")
    parser.add_argument("--timeout-s", type=float, default=120.0)
    args = parser.parse_args()
    rclpy.init()
    tour = Tour()
    tour.wait_active(["slam_toolbox", "bt_navigator"])
    goals = tour_poses(args.world_file, args.places)
    visits = [tour.visit(n, g, args.timeout_s) for n, g in zip(args.places, goals)]
    report = {"world": args.world_file.name, "ok": all(v["ok"] for v in visits), "visits": visits}
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    tour.get_logger().info(json.dumps(report))
    tour.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
