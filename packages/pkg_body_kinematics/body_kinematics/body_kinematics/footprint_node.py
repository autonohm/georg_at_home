#!/usr/bin/env python3
"""Nav2 footprint that follows the arms: base rectangle plus every frame of the pib arms.

- ArmFootprint: reads the pib frames from TF and publishes the footprint to the costmaps
- main: starts the node
"""

import rclpy
import yaml
from geometry_msgs.msg import Point32, Polygon
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener

from body_kinematics.core_footprint import descendants, footprint

NODE_NAME = "arm_footprint"


class ArmFootprint(Node):
    """Publishes the robot footprint, wide or narrow depending on the arm pose."""

    def __init__(self) -> None:
        super().__init__(NODE_NAME)
        p = self.declare_parameter
        self.base_frame = p("base_frame", "base_footprint").value
        self.arm_root = p("arm_root_frame", "pib_waist_link").value
        self.body = list(p("body_m", [-0.30, 0.30, -0.20, 0.20]).value)
        self.margin_m = p("margin_m", 0.04).value
        topics = p(
            "footprint_topics", ["local_costmap/footprint", "global_costmap/footprint"]
        ).value
        self.publishers_ = [self.create_publisher(Polygon, t, 10) for t in topics]
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.width_m = 0.0
        self.create_timer(1.0 / p("rate_hz", 2.0).value, self.on_timer)

    def on_timer(self) -> None:
        """Measure the arms and publish the footprint (the costmaps take only new messages)."""
        points = self._arm_points()
        if not points:
            # without the arm frames the base alone would look narrower than Georg: keep the old one
            self.get_logger().warn(
                f"no TF for the frames below {self.arm_root}: footprint unchanged",
                throttle_duration_sec=10.0,
            )
            return
        corners = footprint(points, self.body, self.margin_m)
        polygon = Polygon(points=[Point32(x=float(x), y=float(y)) for x, y in corners])
        for publisher in self.publishers_:
            publisher.publish(polygon)
        width_m = corners[0][1] - corners[2][1]
        if abs(width_m - self.width_m) > 0.01:
            self.width_m = width_m
            length_m = corners[0][0] - corners[1][0]
            self.get_logger().info(f"footprint {length_m:.2f} m long, {width_m:.2f} m wide")

    def _arm_points(self) -> list[tuple[float, float]]:
        """x, y of every frame below the arm root; empty if any of them is missing in TF."""
        tree = yaml.safe_load(self.tf_buffer.all_frames_as_yaml()) or {}
        parents = {frame: entry["parent"] for frame, entry in tree.items()}
        points = []
        for frame in descendants(parents, self.arm_root):
            try:
                t = self.tf_buffer.lookup_transform(self.base_frame, frame, Time()).transform
            except TransformException:
                return []  # one missing arm frame could be the widest one
            points.append((t.translation.x, t.translation.y))
        return points


def main() -> None:
    """Run the node until Ctrl+C or docker stop; it moves nothing, so there is nothing to stop."""
    rclpy.init()
    node = ArmFootprint()
    try:
        rclpy.spin(node)
    except ExternalShutdownException:
        node.get_logger().info("shut down")


if __name__ == "__main__":
    main()
