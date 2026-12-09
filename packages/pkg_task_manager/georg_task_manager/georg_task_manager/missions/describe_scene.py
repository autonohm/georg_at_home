from georg_task_manager.tasks.Listening import Listening
from georg_task_manager.tasks.Gesture import Gesture
from georg_task_manager.tasks.ReturnToIdle import ReturnToIdle
from georg_task_manager.tasks.Speak import Speak
# not in the image (needs navigate_server): uncomment together with the NavigateObject/DriveRoute tasks below
# from georg_task_manager.tasks.NavigateObject import NavigateObject
# from georg_task_manager.tasks.NavigateObject import DriveRoute
from georg_task_manager.tasks.priority import LOW, MID, HIGH, CRITICAL
from georg_task_manager.tasks.DescribeScene import DescribeScene



# Parameters:

# Listening: ("SPEECH") = Speech detection
#            ("DOORBELL") = Doorbell detection

# Gesture:   ("Movement", camera_vector_x, camera_vector_y, camera_vector_z)
#            Movements: greet_person, point_to, look_at 

def get_mission():

    print("[MISSION] Bar started")

    return [
        DescribeScene(),
        Speak(lambda state: state.scene_description),
        ReturnToIdle()
    ]