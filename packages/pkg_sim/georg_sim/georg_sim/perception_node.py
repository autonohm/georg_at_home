#!/usr/bin/env python3
"""Simulated object detection: Detect and LocateObject from the objects of the sim world.

- SimPerception: serves perception/detect and perception/locate_object, streams what is in view
  on perception/detections (the topic pkg_perception's object_memory listens to)
- main: starts the node
"""

import math
from functools import partial
from pathlib import Path

import yaml
from georg_perception_msgs.action import LocateObject
from georg_perception_msgs.srv import Detect
from nav_msgs.msg import Odometry
from rclpy.action import ActionServer, CancelResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.task import Future
from std_msgs.msg import String
from vision_msgs.msg import Detection3D, Detection3DArray, ObjectHypothesisWithPose

from georg_sim import worlds
from georg_sim.core import Pose
from georg_sim.perception import SceneObject, View, scene_objects, visible_objects
from georg_sim.sim2d_node import run_node
from georg_sim.world import World

NODE_NAME = "sim_perception"
FRAME = "map"
SEARCH_PERIOD_S = 0.2
DEFAULT_LOCATE_TIMEOUT_S = 10.0  # when the goal gives none


class SimPerception(Node):
    """Answers detection requests with the scene objects the camera would see."""

    def __init__(self) -> None:
        """Reads the view parameters, loads the world and creates the interfaces."""
        super().__init__(NODE_NAME)
        param = self.declare_parameter
        self.view = View(
            hfov_rad=math.radians(param("hfov_deg", 69.0).value),
            range_m=param("range_m", 4.0).value,
            occlusion_margin_m=param("occlusion_margin_m", 0.8).value,
        )
        self.path = Path(param("map_file", "/root/georg_maps/Arena.yaml").value)
        self.world, self.objects = _load(self.path)
        self.pose: Pose | None = None
        self.create_subscription(Odometry, "sim/ground_truth", self.on_truth, 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, "sim/world", self.on_world, latched)
        self.detect_service = self.create_service(Detect, "perception/detect", self.on_detect)
        self.stream = self.create_publisher(Detection3DArray, "perception/detections", 10)
        self.create_timer(param("stream_period_s", 0.5).value, self.on_stream_timer)
        self.locate_server = ActionServer(
            self,
            LocateObject,
            "perception/locate_object",
            execute_callback=self.on_locate,
            cancel_callback=lambda _goal: CancelResponse.ACCEPT,
        )

    def on_truth(self, msg: Odometry) -> None:
        """Keeps the true robot pose in the map frame.

        Args:
            msg: Ground truth odometry of the simulator.
        """
        q = msg.pose.pose.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        self.pose = Pose(msg.pose.pose.position.x, msg.pose.pose.position.y, yaw)

    def on_world(self, msg: String) -> None:
        """Loads the objects of the world the simulator switched to.

        Args:
            msg: File name of the current world.
        """
        path = worlds.resolve(msg.data, str(self.path.parent))
        if path is None or Path(path) == self.path:
            return
        self.path = Path(path)
        self.world, self.objects = _load(self.path)
        self.get_logger().info(f"World {self.path.name}: {len(self.objects)} scene objects")

    def on_stream_timer(self) -> None:
        """Publishes the objects in view now (nothing before the first true pose)."""
        if self.pose is None:
            return
        array = Detection3DArray(detections=self._detections([]))
        array.header.frame_id = FRAME
        array.header.stamp = self.get_clock().now().to_msg()
        self.stream.publish(array)

    def on_detect(self, request: Detect.Request, response: Detect.Response) -> Detect.Response:
        """Returns the visible objects, optionally only some classes.

        Args:
            request: Class ids to keep; empty = all.
            response: Response to fill.

        Returns:
            Detections in the map frame, nearest first.
        """
        response.detections = Detection3DArray(detections=self._detections(request.class_ids))
        response.detections.header.frame_id = FRAME
        response.detections.header.stamp = self.get_clock().now().to_msg()
        return response

    async def on_locate(self, goal_handle: ServerGoalHandle) -> LocateObject.Result:
        """Waits until an object of the class is in view, a timeout or cancel.

        Args:
            goal_handle: Goal with class id and timeout in s (0 = default).

        Returns:
            Result with found, the nearest detection and a message.
        """
        goal = goal_handle.request
        timeout = Duration(seconds=goal.timeout_s or DEFAULT_LOCATE_TIMEOUT_S)
        deadline = self.get_clock().now() + timeout
        goal_handle.publish_feedback(LocateObject.Feedback(state=f"looking for {goal.class_id}"))
        while self.get_clock().now() < deadline:
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                return LocateObject.Result(message="canceled")
            found = self._detections([goal.class_id])
            if found:
                goal_handle.succeed()
                return LocateObject.Result(found=True, detection=found[0], message="found")
            await self._pause(SEARCH_PERIOD_S)
        goal_handle.succeed()  # not finding it is an answer, not a failure
        return LocateObject.Result(message=f"no {goal.class_id} in view")

    def _detections(self, class_ids: list[str]) -> list[Detection3D]:
        if self.pose is None:
            return []
        seen = visible_objects(self.objects, self.pose, self.world, self.view)
        stamp = self.get_clock().now().to_msg()
        return [
            _detection(obj, stamp) for obj in seen if not class_ids or obj.category in class_ids
        ]

    async def _pause(self, seconds: float) -> None:
        elapsed = Future()
        timer = self.create_timer(seconds, partial(elapsed.set_result, True))
        await elapsed
        self.destroy_timer(timer)


def _load(path: Path) -> tuple[World, list[SceneObject]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return World.from_yaml(str(path)), scene_objects(data)


def _detection(obj: SceneObject, stamp) -> Detection3D:
    detection = Detection3D()
    detection.header.frame_id = FRAME
    detection.header.stamp = stamp
    detection.id = obj.name
    hypothesis = ObjectHypothesisWithPose()
    hypothesis.hypothesis.class_id = obj.category
    hypothesis.hypothesis.score = 1.0
    hypothesis.pose.pose.position.x, hypothesis.pose.pose.position.y = obj.x, obj.y
    hypothesis.pose.pose.position.z = obj.z
    hypothesis.pose.pose.orientation.w = 1.0
    detection.results = [hypothesis]
    detection.bbox.center = hypothesis.pose.pose
    detection.bbox.size.x, detection.bbox.size.y, detection.bbox.size.z = obj.size
    return detection


def main() -> None:
    """Runs the simulated perception until shutdown."""
    run_node(SimPerception)


if __name__ == "__main__":
    main()
