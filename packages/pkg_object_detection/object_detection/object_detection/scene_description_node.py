#!/usr/bin/env python3
"""Describes what pib's camera sees, from the pib-backend detections of a running model.

- SceneDescription: keeps the last frames per model, answers perception/describe_scene
- main: entry point
"""

from collections import deque

import rclpy
from datatypes.msg import DetectionArray
from georg_perception_msgs.srv import DescribeScene
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy

from object_detection.core_scene import describe, recent, stabilize

NODE_NAME = "scene_description"
FRAMES_KEPT = 100  # per model; more than one window at the camera rate
QOS = QoSProfile(  # matches pib-backend's publisher
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.VOLATILE,
    history=HistoryPolicy.KEEP_LAST,
    depth=10,
)


class SceneDescription(Node):
    """Buffers detections of the configured models and describes the last window on request."""

    def __init__(self) -> None:
        super().__init__(NODE_NAME)
        models = self.declare_parameter("model_ids", [""]).value
        self.window_s = self.declare_parameter("window_s", 1.5).value
        self.min_score = self.declare_parameter("min_score", 0.5).value
        self.max_labels = self.declare_parameter("max_position_labels", 2).value
        self.frames: dict[str, deque] = {model: deque(maxlen=FRAMES_KEPT) for model in models}
        for model in models:
            self.create_subscription(
                DetectionArray,
                f"/detections/{model}",  # absolute: pib-backend's name
                lambda msg, model=model: self.frames[model].append((self._now_s(), msg)),
                QOS,
            )
        self.create_service(DescribeScene, "perception/describe_scene", self.on_describe_scene)

    def on_describe_scene(
        self, request: DescribeScene.Request, response: DescribeScene.Response
    ) -> DescribeScene.Response:
        """Describe the frames of the last window of one model.

        Args:
            request: Model whose detections to describe.
            response: Filled with success and text.

        Returns:
            The filled response; success false without recent frames.
        """
        frames = recent(list(self.frames.get(request.model_id, ())), self._now_s(), self.window_s)
        response.success = bool(frames)
        if not frames:
            response.text = "I could not get an image to describe."
            return response
        response.text = " ".join(describe(*stabilize(frames, self.min_score), self.max_labels))
        return response

    def _now_s(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9


def main() -> None:
    """Run the scene description until shutdown."""
    rclpy.init()
    node = SceneDescription()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
