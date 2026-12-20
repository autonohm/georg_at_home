"""Sample Georg's two lasers and publish them like the SICK driver: lidar1/scan, lidar2/scan.

The merged scan comes from pkg_slam's merger, as on the robot; the engine does not merge.
"""

import math
from collections.abc import Callable
from random import Random

from builtin_interfaces.msg import Time
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

from sim_worlds.pose import Pose
from sim_worlds.world import Point

Raycast = Callable[[Point, list[float], float], list[float]]
QUEUE_SIZE = 10  # reliable like sick_scan_xd (SystemDefaultsQoS), the merger reads with policy 0
RANGE_MIN_M = 0.05


class LidarPublisher:
    """Publish one scan per laser in its own frame, with the angles of the real driver."""

    def __init__(self, node: Node, rng: Random) -> None:
        """Read the laser settings and create the scan publishers.

        Args:
            node: Node that owns the ROS interfaces.
            rng: Seeded simulation random generator.
        """
        param = node.declare_parameter
        mounts = [
            param("lidar1_pose", [0.2, -0.155, 5.497787143782138]).value,
            param("lidar2_pose", [-0.2, 0.155, 2.356194490192345]).value,
        ]
        self.mounts = [Pose(*mount) for mount in mounts]
        count = param("lidar_beams", 241).value
        fov = math.radians(param("lidar_fov_deg", 240.0).value)
        self.angles = [fov * (i / (count - 1) - 0.5) for i in range(count)]
        self.range_max = param("lidar_range_m", 25.0).value
        self.noise = param("lidar_noise_m", 0.0).value
        self.rng = rng
        self.pubs = [
            node.create_publisher(LaserScan, f"lidar{i + 1}/scan", QUEUE_SIZE)
            for i in range(len(self.mounts))
        ]

    def _noisy(self, ranges: list[float]) -> list[float]:
        if not self.noise:
            return ranges
        return [
            max(0.0, r + self.rng.gauss(0.0, self.noise)) if math.isfinite(r) else r for r in ranges
        ]

    def publish(self, pose: Pose, rays: Raycast, stamp: Time, period: float) -> None:
        """Sample both lasers at the current pose.

        Args:
            pose: Current map pose.
            rays: Backend's ray query.
            stamp: Current ROS time.
            period: Time between scans in seconds.
        """
        for i, mount in enumerate(self.mounts):
            origin = pose.advance(mount, 1)
            msg = LaserScan()
            msg.header.frame_id, msg.header.stamp = f"laser{i + 1}_frame", stamp
            msg.angle_min, msg.angle_max = self.angles[0], self.angles[-1]
            msg.angle_increment = self.angles[1] - self.angles[0]
            msg.range_min, msg.range_max = RANGE_MIN_M, self.range_max
            msg.scan_time = period
            msg.ranges = self._noisy(
                rays(origin[:2], [origin.yaw + a for a in self.angles], self.range_max)
            )
            # the SICK driver sends intensities too; the merger expects the field
            msg.intensities = [0.0] * len(msg.ranges)
            self.pubs[i].publish(msg)
