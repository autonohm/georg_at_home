from georg_task_manager.tasks.StartObjectDetection import StartObjectDetection
from georg_task_manager.tasks.StopObjectDetection import StopObjectDetection
from georg_task_manager.tasks.DescribeScene import DescribeScene
from georg_task_manager.tasks.Speak import Speak
from georg_task_manager.tasks.ReturnToIdle import ReturnToIdle
from georg_task_manager.tasks.detection_models import GEORG_MODEL_ID


# Like DescribeScene, but with our own YOLO model (26 household classes:
# fruit, cutlery, bathroom and kitchen items, snacks, drinks).
# The model must be installed in pib-backend once:
#   packages/pkg_object_detection/pib_backend/install_into_pib_backend.sh

def get_mission():

    print("[MISSION] Describe Scene (own model) started")

    return [
        # returns once the camera pipeline runs with the model (a few seconds)
        StartObjectDetection(model_id=GEORG_MODEL_ID),
        DescribeScene(model_id=GEORG_MODEL_ID),
        Speak(lambda state: state.scene_description),
        StopObjectDetection(model_id=GEORG_MODEL_ID),
        ReturnToIdle()
    ]
