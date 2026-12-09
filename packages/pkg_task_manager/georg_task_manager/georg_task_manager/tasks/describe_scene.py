"""Task that describes what pib's camera sees, for Speak to say it.

- DescribeScene: collects detections briefly and stores the text in the mission state
"""

from typing import Any

from datatypes.msg import DetectionArray
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy

from .base import BaseTask
from .detection import COCO_MODEL_ID, detection_topic
from .priority import TaskPriority
from .scene_text import describe, stabilize
from .wait import POLL_S, wait_until

QOS = QoSProfile(  # matches pib-backend's publisher
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.VOLATILE,
    history=HistoryPolicy.KEEP_LAST,
    depth=10,
)
COLLECT_S = 1.5
MIN_SCORE = 0.5
MAX_POSITION_LABELS = 2


class DescribeScene(BaseTask):
    """Stores state.scene_description (two sentences) and state.scene_sentences."""

    def __init__(self, model_id: str = COCO_MODEL_ID, priority: TaskPriority = TaskPriority.LOW):
        """Stores the model to listen to; it must already run (StartDetection).

        Args:
            model_id: Detection model, see tasks/detection.py.
            priority: What a failure means for the mission.
        """
        super().__init__(f"DescribeScene({model_id})", priority)
        self.topic = detection_topic(model_id)

    async def run(self, robot: Any, state: Any) -> bool:
        """Collects detections for COLLECT_S and builds the description.

        Args:
            robot: Georg with node.
            state: Mission state; gets scene_description and scene_sentences.

        Returns:
            False if no detections arrived (model not running, no camera in the sim).
        """
        frames: list = []
        sub = robot.node.create_subscription(DetectionArray, self.topic, frames.append, QOS)
        await wait_until(robot.node.get_clock(), lambda: False, COLLECT_S, state, POLL_S)
        robot.node.destroy_subscription(sub)
        if not frames:
            state.scene_sentences = ["I could not get an image to describe."]
        else:
            state.scene_sentences = describe(*stabilize(frames, MIN_SCORE), MAX_POSITION_LABELS)
        state.scene_description = " ".join(state.scene_sentences)
        return bool(frames)
