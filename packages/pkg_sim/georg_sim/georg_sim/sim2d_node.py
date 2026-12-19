#!/usr/bin/env python3
"""Run the simulated drive, lidars and odometry on a shared ROS clock.

- Sim2D receives limited drive commands and publishes measurements.
- ResetSim and sim/set_world restore a stopped base at the map's start pose.
- sim/set_pose puts it anywhere on free floor (Lichtblick: publish pose estimate).
"""

from collections.abc import Callable
from pathlib import Path
from random import Random

import rclpy
import yaml
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from georg_sim_msgs.action import ResetSim
from rclpy.action import ActionServer
from rclpy.action.server import ServerGoalHandle
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from slam_toolbox.srv import Reset
from std_msgs.msg import String

from georg_sim import worlds
from georg_sim.core import CommandBuffer, PlanarBase, Pose, yaw_of
from georg_sim.lidar import LidarPublisher
from georg_sim.odometry import OdometryPublisher
from georg_sim.world import World

DEFAULT_MAP = "/root/georg_maps/Arena.yaml"  # overridden by config/params.yaml


def _start(path: Path) -> Pose:
    with path.open(encoding="utf-8") as stream:
        objects = (yaml.safe_load(stream) or {}).get("objects") or {}
    for obj in objects.values():
        if obj.get("type") == "sim_start":
            return Pose(*map(float, obj["position"][:2]), 0.0)
    return Pose(1.0, 0.1, 0.0)


class Sim2D(Node):
    """Run a planar simulator using the selected physics backend."""

    def __init__(self) -> None:
        super().__init__("georg_sim")
        param = self.declare_parameter
        self.path = Path(param("map_file", DEFAULT_MAP).value).resolve()
        self.maps_dir = str(Path(param("maps_dir", "/root/georg_maps").value).resolve())
        start = _start(self.path)
        self.start = Pose(
            *(param("start_" + key, value).value for key, value in zip(Pose._fields, start))
        )
        self.radius = param("robot_radius_m", 0.2).value
        self.viewer = param("viewer", False).value
        self.commands = CommandBuffer(
            param("cmd_latency_s", 0.0).value, param("cmd_timeout_s", 0.5).value
        )
        rng = Random(param("random_seed", 7).value)
        self.world = World.from_yaml(self.path)
        self.base = self._make_base(self.world, self.start)
        self.odom = OdometryPublisher(self, rng, self.start)
        self.lidar = LidarPublisher(self, rng)
        if param("publish_base_link_tf", True).value:
            self.odom.publish_mounts(self.lidar.mounts, self.get_clock().now().to_msg())
        self._world_interfaces()
        self.create_subscription(Twist, "cmd_vel", self._on_command, qos_profile_sensor_data)
        self.last_step = self._now()
        self.scan_period = 1.0 / param("scan_hz", 10.0).value
        self.create_timer(1.0 / param("physics_hz", 50.0).value, self._step)
        self.create_timer(self.scan_period, self._scan)
        self.get_logger().info(f"Simulating {self.path.name} from {self.start}")

    def _world_interfaces(self) -> None:
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.world_pub = self.create_publisher(String, "sim/world", qos)
        self.worlds_pub = self.create_publisher(String, "sim/worlds", qos)
        self.slam_reset = self.create_client(
            Reset, "slam_toolbox/reset", callback_group=MutuallyExclusiveCallbackGroup()
        )
        self.reset_server = ActionServer(self, ResetSim, "sim/reset", self._on_reset)
        self.create_subscription(String, "sim/set_world", self._on_world, 10)
        self.create_subscription(PoseWithCovarianceStamped, "sim/set_pose", self._on_set_pose, 10)
        self._publish_world()

    def _publish_world(self) -> None:
        self.world_pub.publish(String(data=worlds.name_of(str(self.path), self.maps_dir)))
        self.worlds_pub.publish(String(data=worlds.worlds_json(self.maps_dir)))

    def _make_base(self, world: World, start: Pose) -> PlanarBase:
        return PlanarBase(world, start, self.radius)

    def _now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def _on_command(self, message: Twist) -> None:
        self.commands.push(self._now(), (message.linear.x, message.linear.y, message.angular.z))

    def _step(self) -> None:
        now = self._now()
        dt, self.last_step = max(0.0, now - self.last_step), now
        cmd = self.commands.at(now)
        velocity = self.base.step(cmd, dt)
        self.odom.publish(self.base.pose, velocity, dt, self.get_clock().now().to_msg())

    def _scan(self) -> None:
        self.lidar.publish(
            self.base.pose, self.base.rays, self.get_clock().now().to_msg(), self.scan_period
        )

    def _on_world(self, message: String) -> None:
        path = worlds.resolve(message.data, self.maps_dir)
        if self.viewer or path is None:
            self.get_logger().warn(f"World switch unavailable for {message.data!r}")
            self._publish_world()
            return
        try:
            world, start = World.from_yaml(path), _start(Path(path))
            base = self._make_base(world, start)
        except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
            self.get_logger().error(f"Cannot load {path}: {exc}")
            return
        self.path, self.world, self.start, self.base = Path(path), world, start, base
        self._clear_motion(self.start)
        if self.slam_reset.service_is_ready():
            self.slam_reset.call_async(Reset.Request())
        self._publish_world()

    def _on_set_pose(self, message: PoseWithCovarianceStamped) -> None:
        p, q = message.pose.pose.position, message.pose.pose.orientation
        pose = Pose(p.x, p.y, yaw_of(q.x, q.y, q.z, q.w))
        if not self.base.place(pose):
            self.get_logger().warn(f"Not placing Georg at {pose}: no free floor there")
            return
        self._clear_motion(pose)
        if self.slam_reset.service_is_ready():  # the old map does not fit the jumped pose
            self.slam_reset.call_async(Reset.Request())
        self.get_logger().info(f"Placed Georg at {pose}")

    def _clear_motion(self, pose: Pose) -> None:
        self.commands.clear()
        self.odom.pose = pose
        self.last_step = self._now()

    def _reset_base(self) -> None:
        self.base.pose = self.start

    async def _on_reset(self, goal: ServerGoalHandle) -> ResetSim.Result:
        self._reset_base()
        self._clear_motion(self.start)
        ok = True
        if goal.request.clear_map:
            ok = self.slam_reset.service_is_ready()
            if ok:
                response = await self.slam_reset.call_async(Reset.Request())
                ok = response is not None and response.result == Reset.Response.RESULT_SUCCESS
        if ok:
            goal.succeed()
        else:
            goal.abort()
        message = "Base reset" if ok else "Base reset, SLAM map reset failed"
        return ResetSim.Result(success=ok, message=message)


def run_node(factory: Callable[[], Node]) -> None:
    """Spin a simulator node and release its resources on shutdown.

    Args:
        factory: Node constructor.
    """
    rclpy.init()
    node = factory()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def main() -> None:
    """Start the planar simulator."""
    run_node(Sim2D)


if __name__ == "__main__":
    main()
