"""Georg's pose in the map: from TF, and as a goal message.

- PoseTracker: keeps state.map_pose from TF map -> base_footprint
- pose_stamped: (x, y, yaw_deg) as a PoseStamped in the map frame
"""

import math
from typing import Any

from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener

MAP_POSE_PERIOD_S = 0.2


class PoseTracker:
    """Writes state.map_pose from TF map -> base_footprint."""

    def __init__(self, node: Node, state: Any) -> None:
        """Listens to TF.

        Args:
            node: Node that owns the listener and the timer.
            state: Run state; its map_pose is written.
        """
        self.state = state
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, node)
        node.create_timer(MAP_POSE_PERIOD_S, self.on_map_pose_timer)

    def on_map_pose_timer(self) -> None:
        """Updates state.map_pose; None without SLAM."""
        try:
            transform = self.tf_buffer.lookup_transform("map", "base_footprint", Time())
        except TransformException:
            self.state.map_pose = None
            return
        q = transform.transform.rotation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        position = transform.transform.translation
        self.state.map_pose = (position.x, position.y, math.degrees(yaw))


def pose_stamped(x: float, y: float, yaw_deg: float) -> PoseStamped:
    """Pose in the map frame.

    Args:
        x: Position along x [m].
        y: Position along y [m].
        yaw_deg: Heading, counterclockwise from x [deg].

    Returns:
        The PoseStamped without time stamp.
    """
    pose = PoseStamped()
    pose.header.frame_id = "map"
    pose.pose.position.x, pose.pose.position.y = float(x), float(y)
    pose.pose.orientation.z = math.sin(math.radians(yaw_deg) / 2.0)
    pose.pose.orientation.w = math.cos(math.radians(yaw_deg) / 2.0)
    return pose
