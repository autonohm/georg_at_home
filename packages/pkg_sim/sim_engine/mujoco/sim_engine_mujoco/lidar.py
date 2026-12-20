"""Sample the simulator's centre lidar or two mounted lasers and publish merged scans."""

import math
from collections.abc import Callable
from random import Random

from builtin_interfaces.msg import Time
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

from sim_worlds.pose import Pose
from sim_worlds.world import Point

Raycast = Callable[[Point, list[float], float], list[float]]


def _scan(
    frame: str, stamp: Time, angles: list[float], limits: tuple[float, float], ranges: list[float]
) -> LaserScan:
    msg = LaserScan()
    msg.header.frame_id, msg.header.stamp = frame, stamp
    msg.angle_min, msg.angle_max = angles[0], angles[-1]
    msg.angle_increment = angles[1] - angles[0]
    msg.range_min, msg.range_max = limits
    msg.ranges = ranges
    return msg


def _merge(bins: list[float], mount: Pose, angles: list[float], ranges: list[float]) -> None:
    for angle, distance in zip(angles, ranges):
        if not math.isfinite(distance) or distance < 0.3:
            continue
        x = mount.x + distance * math.cos(mount.yaw + angle)
        y = mount.y + distance * math.sin(mount.yaw + angle)
        index = int((math.atan2(y, x) + math.pi) / math.tau * len(bins)) % len(bins)
        bins[index] = min(bins[index], math.hypot(x, y))


class LidarPublisher:
    """Publish scans in the same frames and angular bins as the simulated sensors."""

    def __init__(self, node: Node, rng: Random) -> None:
        """Read sensor settings and create scan publishers.

        Args:
            node: Node that owns the ROS interfaces.
            rng: Seeded simulation random generator.
        """
        param = node.declare_parameter
        robot = param("lidar_mode", "center").value == "robot"
        mounts = [
            param("lidar1_pose", [0.2, -0.155, 5.497787143782138]).value,
            param("lidar2_pose", [-0.2, 0.155, 2.356194490192345]).value,
        ]
        self.mounts = [Pose(*mount) for mount in mounts] if robot else []
        count = param("scan_beams", 360).value
        self.center_angles = [-math.pi + math.tau * i / count for i in range(count)]
        count = param("lidar_beams", 271).value
        fov = math.radians(param("lidar_fov_deg", 270.0).value)
        self.local_angles = [fov * (i / (count - 1) - 0.5) for i in range(count)]
        self.limits = (param("scan_range_m", 12.0).value, param("lidar_range_m", 25.0).value)
        self.noise = param("lidar_noise_m", 0.0).value
        self.rng = rng
        self.pubs = [
            node.create_publisher(LaserScan, topic, qos_profile_sensor_data)
            for topic in ("scan", "merged_scan")
        ]
        self.lasers = [
            node.create_publisher(LaserScan, f"lidar{i + 1}/scan", qos_profile_sensor_data)
            for i in range(len(self.mounts))
        ]

    def _noisy(self, ranges: list[float]) -> list[float]:
        if not self.noise:
            return ranges
        return [
            max(0.0, r + self.rng.gauss(0.0, self.noise)) if math.isfinite(r) else r for r in ranges
        ]

    def publish(self, pose: Pose, rays: Raycast, stamp: Time, period: float) -> None:
        """Sample both physical sensors or a single centre scan.

        Args:
            pose: Current map pose.
            rays: Backend's ray query.
            stamp: Current ROS time.
            period: Time between scans in seconds.
        """
        if self.mounts:
            bins = [math.inf] * 360
            angles = [-math.pi + math.tau * i / len(bins) for i in range(len(bins))]
            for i, mount in enumerate(self.mounts):
                origin = pose.advance(mount, 1)
                ranges = self._noisy(
                    rays(origin[:2], [origin.yaw + a for a in self.local_angles], self.limits[1])
                )
                msg = _scan(
                    f"laser{i + 1}_frame", stamp, self.local_angles, (0.05, self.limits[1]), ranges
                )
                msg.scan_time = period
                self.lasers[i].publish(msg)
                _merge(bins, mount, self.local_angles, ranges)
            merged = _scan("base_link", stamp, angles, (0.3, self.limits[1]), bins)
        else:
            ranges = self._noisy(
                rays(pose[:2], [pose.yaw + a for a in self.center_angles], self.limits[0])
            )
            merged = _scan("base_link", stamp, self.center_angles, (0.1, self.limits[0]), ranges)
        merged.scan_time = period
        for publisher in self.pubs:
            publisher.publish(merged)
