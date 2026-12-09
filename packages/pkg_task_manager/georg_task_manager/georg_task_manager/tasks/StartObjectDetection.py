from .base import BaseTask
from .timeout_watcher import wait_for_service_result
from .priority import TaskPriority
from .detection_models import COCO_MODEL_ID
from datatypes.srv import StartModel


class StartObjectDetection(BaseTask):
    """Start an object detection model on the camera (default: pib's COCO model)."""

    def __init__(self, priority=TaskPriority.LOW, model_id=COCO_MODEL_ID):
        super().__init__(f"StartObjectDetection({model_id})", priority)
        self.model_id = model_id

    async def run(self, robot, state):
        request = StartModel.Request()
        request.model_id = self.model_id
        request.shaves = 0  # 0 = the model's own shave count from the camera's manifest
        request.owner = 'Taskmanagement'

        response = await wait_for_service_result(
            robot.start_model_client,
            request,
            timeout=60.0,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        if response is not None:
            print(f"[TASK] StartObjectDetection({self.model_id}): {response.message}")
        return response is not None
