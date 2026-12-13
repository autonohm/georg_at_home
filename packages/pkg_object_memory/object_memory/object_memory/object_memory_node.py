#!/usr/bin/env python3
"""Object memory: remembers every object seen on perception/detections, answers list_objects.

- ObjectMemory: subscribes to perception/detections, serves perception/list_objects and
  perception/forget (empties the memory, e.g. between evaluation runs), publishes the objects
  as a point cloud for the Nav2 costmap
- main: entry point
"""

import rclpy
from georg_perception_msgs.srv import ListObjects
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import PointCloud2
from sensor_msgs_py.point_cloud2 import create_cloud_xyz32
from std_srvs.srv import Trigger
from vision_msgs.msg import Detection3D, Detection3DArray, ObjectHypothesisWithPose

from object_memory.core import Observation, Remembered, merge, select

NODE_NAME = "object_memory"
FRAME = "map"
NS_PER_S = 1e9


class ObjectMemory(Node):
    """Keeps one entry per object Georg has seen, in the map frame."""

    def __init__(self) -> None:
        super().__init__(NODE_NAME)
        self.radius_m = self.declare_parameter("merge_radius_m", 0.3).value
        self.memory: list[Remembered] = []
        self.create_subscription(Detection3DArray, "perception/detections", self.on_detections, 10)
        self.create_service(ListObjects, "perception/list_objects", self.on_list_objects)
        self.create_service(Trigger, "perception/forget", self.on_forget)
        self.cloud = self.create_publisher(PointCloud2, "perception/objects_cloud", 10)

    def on_detections(self, msg: Detection3DArray) -> None:
        """Merges detections in the map frame into the memory.

        Args:
            msg: Objects in view now.
        """
        if msg.header.frame_id != FRAME:
            self.get_logger().warn(
                f"ignoring detections in frame '{msg.header.frame_id}', expected {FRAME}",
                throttle_duration_sec=10.0,
            )
            return
        stamp_s = Time.from_msg(msg.header.stamp).nanoseconds / NS_PER_S
        seen = [_observation(d, stamp_s) for d in msg.detections if d.results]
        known = len(self.memory)
        merge(self.memory, seen, self.radius_m)
        for item in self.memory[known:]:
            self.get_logger().info(f"new object {item.class_id} at ({item.x:.2f}, {item.y:.2f})")
        self.cloud.publish(create_cloud_xyz32(msg.header, [(i.x, i.y, i.z) for i in self.memory]))

    def on_list_objects(
        self, request: ListObjects.Request, response: ListObjects.Response
    ) -> ListObjects.Response:
        """Returns the remembered objects of the requested classes.

        Args:
            request: Classes; empty = all.
            response: Response to fill.

        Returns:
            One detection per object, most recently seen first.
        """
        response.objects.header.frame_id = FRAME
        response.objects.header.stamp = self.get_clock().now().to_msg()
        response.objects.detections = [
            _detection(item) for item in select(self.memory, request.class_ids)
        ]
        return response

    def on_forget(self, _request: Trigger.Request, response: Trigger.Response) -> Trigger.Response:
        """Empties the memory.

        Args:
            _request: Empty.
            response: Response to fill.

        Returns:
            Success and how many objects were forgotten.
        """
        response.message = f"forgot {len(self.memory)} objects"
        self.memory.clear()
        self.get_logger().info(response.message)
        response.success = True
        return response


def _observation(detection: Detection3D, stamp_s: float) -> Observation:
    hypothesis = detection.results[0]
    position = hypothesis.pose.pose.position
    return Observation(hypothesis.hypothesis.class_id, position.x, position.y, position.z, stamp_s)


def _detection(item: Remembered) -> Detection3D:
    detection = Detection3D()
    detection.header.frame_id = FRAME
    detection.header.stamp = Time(nanoseconds=int(item.last_seen_s * NS_PER_S)).to_msg()
    hypothesis = ObjectHypothesisWithPose()
    hypothesis.hypothesis.class_id = item.class_id
    hypothesis.hypothesis.score = 1.0
    position = hypothesis.pose.pose.position
    position.x, position.y, position.z = item.x, item.y, item.z
    hypothesis.pose.pose.orientation.w = 1.0
    detection.results = [hypothesis]
    return detection


def main() -> None:
    """Run the object memory until Ctrl+C or docker stop (SIGINT)."""
    rclpy.init()
    node = ObjectMemory()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass  # normal end: the memory holds nothing that must be saved
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
