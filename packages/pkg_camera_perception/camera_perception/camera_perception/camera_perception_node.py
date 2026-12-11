#!/usr/bin/env python3
"""Perception from the camera: 3D detections of yolo_ros as Georg's perception interfaces.

- CameraPerception: streams perception/detections, serves perception/detect and
  perception/locate_object from what the camera detector sees (sim and robot)
- main: starts the node
"""

import contextlib

import rclpy
from georg_perception_msgs.action import LocateObject
from georg_perception_msgs.srv import Detect
from rclpy.action import ActionServer, CancelResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.task import Future
from rclpy.time import Time
from vision_msgs.msg import Detection3D, Detection3DArray, ObjectHypothesisWithPose
from yolo_msgs.msg import Detection, DetectionArray

from camera_perception.core import Seen, recent, usable

NODE_NAME = "camera_perception"
FRAME = "map"


class CameraPerception(Node):
    """Keeps the latest usable detections and answers perception requests with them."""

    def __init__(self) -> None:
        """Reads the filter parameters and creates the interfaces."""
        super().__init__(NODE_NAME)
        param = self.declare_parameter
        self.min_score = param("min_score", 0.5).value
        self.max_size_m = param("max_size_m", 0.6).value
        self.max_age_s = param("max_age_s", 1.0).value
        self.default_timeout_s = param("default_locate_timeout_s", 10.0).value
        self.seen: list[Seen] = []
        self.searches: dict[bytes, tuple[str, Future]] = {}
        self.stream = self.create_publisher(Detection3DArray, "perception/detections", 10)
        topic = param("detections_topic", "yolo/chest/detections_3d").value
        self.create_subscription(DetectionArray, topic, self.on_detections, 10)
        self.detect_service = self.create_service(Detect, "perception/detect", self.on_detect)
        self.locate_server = ActionServer(
            self,
            LocateObject,
            "perception/locate_object",
            execute_callback=self.on_locate,
            cancel_callback=self.on_cancel,
        )

    def on_detections(self, msg: DetectionArray) -> None:
        """Keeps the usable detections of one image, streams them and ends matching searches.

        Args:
            msg: 3D detections of one camera image (bbox3d in the map frame).
        """
        stamp_s = Time.from_msg(msg.header.stamp).nanoseconds * 1e-9
        wrong = [d.bbox3d.frame_id for d in msg.detections if d.bbox3d.frame_id != FRAME]
        if wrong:
            self.get_logger().error(
                f"3D boxes in {wrong[0]}, need {FRAME}: set target_frame of yolo_ros",
                throttle_duration_sec=10.0,
            )
            return
        self.seen = [
            s
            for s in (_seen(d, stamp_s) for d in msg.detections)
            if usable(s, self.min_score, self.max_size_m)
        ]
        self.stream.publish(self._array(self.seen))
        for class_id, answer in self.searches.values():
            self._answer_if_seen(class_id, answer)

    def on_detect(self, request: Detect.Request, response: Detect.Response) -> Detect.Response:
        """Returns the current detections, optionally only some classes.

        Args:
            request: Class ids to keep; empty = all.
            response: Response to fill.

        Returns:
            Current detections in the map frame, highest score first.
        """
        response.detections = self._array(self._current(request.class_ids))
        return response

    async def on_locate(self, goal_handle: ServerGoalHandle) -> LocateObject.Result:
        """Waits until the camera sees an object of the class, a timeout or cancel.

        Args:
            goal_handle: Goal with class id and timeout in s (0 = default).

        Returns:
            Result with found, the best detection and a message.
        """
        goal = goal_handle.request
        key = bytes(goal_handle.goal_id.uuid)
        answer = Future()
        self.searches[key] = (goal.class_id, answer)
        timer = self.create_timer(
            goal.timeout_s or self.default_timeout_s, lambda: _resolve(answer, None)
        )
        goal_handle.publish_feedback(LocateObject.Feedback(state=f"looking for {goal.class_id}"))
        self._answer_if_seen(goal.class_id, answer)
        detection = await answer
        self.destroy_timer(timer)
        del self.searches[key]
        if goal_handle.is_cancel_requested:
            goal_handle.canceled()
            return LocateObject.Result(message="canceled")
        goal_handle.succeed()  # not finding it is an answer, not a failure
        if detection is None:
            return LocateObject.Result(message=f"no {goal.class_id} in view")
        return LocateObject.Result(found=True, detection=detection, message="found")

    def on_cancel(self, goal_handle: ServerGoalHandle) -> CancelResponse:
        """Ends the search of a canceled goal.

        Args:
            goal_handle: The goal to cancel.

        Returns:
            Always accept.
        """
        search = self.searches.get(bytes(goal_handle.goal_id.uuid))
        if search is not None:
            _resolve(search[1], None)
        return CancelResponse.ACCEPT

    def _current(self, class_ids: list[str]) -> list[Seen]:
        now_s = self.get_clock().now().nanoseconds * 1e-9
        return recent(self.seen, now_s, self.max_age_s, list(class_ids))

    def _answer_if_seen(self, class_id: str, answer: Future) -> None:
        found = self._current([class_id])
        if found:
            _resolve(answer, _detection(found[0], self.get_clock().now().to_msg()))

    def _array(self, seen: list[Seen]) -> Detection3DArray:
        array = Detection3DArray()
        array.header.frame_id = FRAME
        array.header.stamp = self.get_clock().now().to_msg()
        array.detections = [_detection(s, array.header.stamp) for s in seen]
        return array


def _seen(detection: Detection, stamp_s: float) -> Seen:
    box = detection.bbox3d
    position = (box.center.position.x, box.center.position.y, box.center.position.z)
    size = (box.size.x, box.size.y, box.size.z)
    return Seen(detection.class_name, detection.score, position, size, stamp_s)


def _detection(seen: Seen, stamp) -> Detection3D:
    detection = Detection3D()
    detection.header.frame_id = FRAME
    detection.header.stamp = stamp
    hypothesis = ObjectHypothesisWithPose()
    hypothesis.hypothesis.class_id = seen.class_id
    hypothesis.hypothesis.score = seen.score
    position = hypothesis.pose.pose.position
    position.x, position.y, position.z = seen.position
    hypothesis.pose.pose.orientation.w = 1.0
    detection.results = [hypothesis]
    detection.bbox.center = hypothesis.pose.pose
    detection.bbox.size.x, detection.bbox.size.y, detection.bbox.size.z = seen.size
    return detection


def _resolve(answer: Future, value: Detection3D | None) -> None:
    if not answer.done():
        answer.set_result(value)


def main() -> None:
    """Runs the camera perception until Ctrl+C or docker stop (SIGINT)."""
    rclpy.init()  # Jazzy's rclpy.init() is no context manager
    node = CameraPerception()
    with contextlib.suppress(KeyboardInterrupt, ExternalShutdownException):
        rclpy.spin(node)  # Ctrl+C or docker stop: nothing to save, nothing moves
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
