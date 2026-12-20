#!/usr/bin/env python3
"""P5 gate step: the Nav2 footprint follows the arms – wide before, narrow after pib/pose fahren.

- FootprintCheck: reads the footprint Nav2 uses and sends the named pose
- main: writes <output> as JSON; exit code 1 if the footprint did not get narrow enough
"""

import argparse
import json
import math
import time
from collections.abc import Callable
from pathlib import Path

import rclpy
from geometry_msgs.msg import PolygonStamped
from georg_gesture_msgs.action import PibPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.node import Node

MAX_WIDTH_M = 0.60  # drive pose: narrower than the 0.69 m bedroom door of the arena
WAIT_S = 30.0


class FootprintCheck(Node):
    """Watches the published footprint of the local costmap."""

    def __init__(self) -> None:
        super().__init__("drive_pose_check")
        self.size: tuple[float, float] | None = None  # length, width [m]
        self.yaw_rad = 0.0
        self.create_subscription(Odometry, "odom/lidar", self.on_odom, 10)
        self.create_subscription(
            PolygonStamped, "local_costmap/published_footprint", self.on_footprint, 10
        )
        self.pose_client = ActionClient(self, PibPose, "pib/pose")

    def on_odom(self, message: Odometry) -> None:
        """Store the heading of the robot in the odom frame.

        Args:
            message: Odometry of the base.
        """
        q = message.pose.pose.orientation
        self.yaw_rad = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y**2 + q.z**2))

    def on_footprint(self, message: PolygonStamped) -> None:
        """Store length and width of the footprint along the robot axes.

        Args:
            message: Footprint the local costmap works with, turned with the robot into odom.
        """
        c, s = math.cos(self.yaw_rad), math.sin(self.yaw_rad)
        xs = [c * p.x + s * p.y for p in message.polygon.points]
        ys = [-s * p.x + c * p.y for p in message.polygon.points]
        self.size = (round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3))

    def wait_for(self, done: Callable[[], bool], timeout_s: float) -> bool:
        """Spin until a condition holds.

        Args:
            done: Condition without arguments.
            timeout_s: Longest wait in seconds.
        Returns:
            True if the condition held in time.
        """
        end = time.monotonic() + timeout_s  # wall time: the gate's own limit, not the sim clock
        while not done() and time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.1)
        return bool(done())

    def send_pose(self, name: str) -> bool:
        """Send a named pose and wait for its result.

        Args:
            name: Pose of the pose library (pkg_pib_model pib_poses.yaml).
        Returns:
            True if the pose was reached.
        """
        if not self.pose_client.wait_for_server(timeout_sec=WAIT_S):
            return False
        sent = self.pose_client.send_goal_async(PibPose.Goal(pose=name))
        if not self.wait_for(sent.done, WAIT_S) or not sent.result().accepted:
            return False
        result = sent.result().get_result_async()
        return self.wait_for(result.done, WAIT_S) and bool(result.result().result.success)


def main() -> None:
    """Measure the footprint, send the drive pose, measure again and write the JSON.

    Raises:
        SystemExit: The footprint did not get narrow enough.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", type=Path)
    parser.add_argument("--pose", default="fahren")
    args = parser.parse_args()
    rclpy.init()
    check = FootprintCheck()
    check.wait_for(lambda: check.size is not None, WAIT_S)
    before = check.size
    pose_ok = check.send_pose(args.pose)
    narrow = check.wait_for(lambda: check.size is not None and check.size[1] <= MAX_WIDTH_M, WAIT_S)
    report = {
        "pose": args.pose,
        "pose_reached": pose_ok,
        "footprint_before_m": before,
        "footprint_after_m": check.size,
        "max_width_m": MAX_WIDTH_M,
        "ok": pose_ok and narrow,
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    check.get_logger().info(json.dumps(report))
    check.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
