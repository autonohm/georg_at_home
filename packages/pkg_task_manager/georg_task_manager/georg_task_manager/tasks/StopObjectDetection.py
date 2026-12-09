from .base import BaseTask
from .timeout_watcher import wait_for_service_result
from .priority import TaskPriority
from .detection_models import COCO_MODEL_ID
from datatypes.srv import StopModel


class StopObjectDetection(BaseTask):
    """Stop an object detection model on the camera (default: pib's COCO model)."""

    def __init__(self, priority=TaskPriority.LOW, model_id=COCO_MODEL_ID):
        super().__init__(f"StopObjectDetection({model_id})", priority)
        self.model_id = model_id

    async def run(self, robot, state):
        request = StopModel.Request()
        request.model_id = self.model_id
        request.owner = 'Taskmanagement'

        response = await wait_for_service_result(
            robot.stop_model_client,
            request,
            timeout=60.0,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        return response is not None
