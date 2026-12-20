#!/usr/bin/env python3
"""Simulated object detection: Detect and LocateObject from the objects of the sim world.

- SimPerception: serves perception/detect and perception/locate_object, streams what is in view
  on perception/detections (the topic pkg_object_memory listens to); objects from sim/objects
- main: starts the node
"""

import math
from functools import partial
from pathlib import Path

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
from vision_msgs.msg import Detection3D, Detection3DArray

from sim_perception.perception import View, visible_objects
from sim_worlds import worlds
from sim_worlds.node import run_node
from sim_worlds.object_msgs import from_detections, to_detections
from sim_worlds.pose import Pose
from sim_worlds.scene_object import SceneObject
from sim_worlds.world import World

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
        self.maps_dir = param("maps_dir", "/root/georg_maps").value
        self.world = World.from_yaml(str(self.path))
        self.objects: list[SceneObject] = []
        self.pose: Pose | None = None
        self.create_subscription(Odometry, "sim/ground_truth", self.on_truth, 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, "sim/world", self.on_world, latched)
        self.create_subscription(Detection3DArray, "sim/objects", self.on_objects, latched)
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

    def on_objects(self, msg: Detection3DArray) -> None:
        """Takes the objects of the world as they are now.

        Args:
            msg: All objects, from sim_objects.
        """
        self.objects = from_detections(msg)

    def on_world(self, msg: String) -> None:
        """Loads the walls and furniture of the world the simulator switched to.

        Args:
            msg: File name of the current world.
        """
        path = worlds.resolve(msg.data, self.maps_dir)
        if path is None or Path(path) == self.path:
            return
        self.path = Path(path)
        self.world = World.from_yaml(str(self.path))
        self.get_logger().info(f"World {self.path.name}")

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
        wanted = [obj for obj in seen if not class_ids or obj.category in class_ids]
        return list(to_detections(wanted, FRAME, self.get_clock().now().to_msg()).detections)

    async def _pause(self, seconds: float) -> None:
        elapsed = Future()
        timer = self.create_timer(seconds, partial(elapsed.set_result, True))
        await elapsed
        self.destroy_timer(timer)


def main() -> None:
    """Runs the simulated perception until shutdown."""
    run_node(SimPerception)


if __name__ == "__main__":
    main()
