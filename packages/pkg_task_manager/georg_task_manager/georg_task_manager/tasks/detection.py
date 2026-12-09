"""Tasks that start and stop detection models on pib's camera (pib-backend services).

A running model publishes its detections on /detections/<model_id>.

- StartDetection, StopDetection: tasks around /start_model and /stop_model
- COCO_MODEL_ID, GEORG_MODEL_ID, FACE_MODEL_ID: the models the missions use
- detection_topic: topic of a model's detections
"""

from typing import Any

from datatypes.srv import StartModel, StopModel

from .base import BaseTask
from .priority import TaskPriority
from .timeout_watcher import wait_for_service_result

COCO_MODEL_ID = "yolov6n_coco_640x640"  # pib stock model, 80 COCO classes
# own model, 26 household classes; install with
# packages/pkg_object_detection/pib_backend/install_into_pib_backend.sh
GEORG_MODEL_ID = "georg_yolov8n_26"
FACE_MODEL_ID = "face_detection_yunet_160x120"
FACE_SHAVES = 4  # 0 = the model's own shave count from the camera's manifest
OWNER = "Taskmanagement"  # pib-backend keeps a model running while any owner needs it
SERVICE_TIMEOUT_S = 60.0  # loading a model onto the camera takes a while


class StartDetection(BaseTask):
    """Starts a detection model on the camera."""

    def __init__(self, model_id: str, priority: TaskPriority = TaskPriority.LOW, shaves: int = 0):
        """Stores the model.

        Args:
            model_id: Model of the camera manifest, e.g. COCO_MODEL_ID.
            priority: What a failure means for the mission.
            shaves: Camera compute units; 0 = the model's default.
        """
        super().__init__(f"StartDetection({model_id})", priority)
        self.request = StartModel.Request(model_id=model_id, shaves=shaves, owner=OWNER)

    async def run(self, robot: Any, state: Any) -> bool:
        """Calls /start_model.

        Args:
            robot: Georg with start_model_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if pib-backend answered.
        """
        return await _call(robot.start_model_client, self.request, state)


class StopDetection(BaseTask):
    """Stops a detection model on the camera."""

    def __init__(self, model_id: str, priority: TaskPriority = TaskPriority.LOW):
        """Stores the model.

        Args:
            model_id: Model to stop.
            priority: What a failure means for the mission.
        """
        super().__init__(f"StopDetection({model_id})", priority)
        self.request = StopModel.Request(model_id=model_id, owner=OWNER)

    async def run(self, robot: Any, state: Any) -> bool:
        """Calls /stop_model.

        Args:
            robot: Georg with stop_model_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if pib-backend answered.
        """
        return await _call(robot.stop_model_client, self.request, state)


def detection_topic(model_id: str) -> str:
    """Returns the topic of a model's detections.

    Args:
        model_id: Model of the camera manifest.

    Returns:
        Absolute topic name (pib-backend's).
    """
    return f"/detections/{model_id}"


async def _call(client: Any, request: Any, state: Any) -> bool:
    response = await wait_for_service_result(
        client, request, timeout=SERVICE_TIMEOUT_S, abort_check=lambda: state.abort_requested
    )
    return response is not None
