from georg_task_manager.tasks.StartFaceTracking import StartFaceTracking
from georg_task_manager.tasks.StopFaceTracking import StopFaceTracking
from georg_task_manager.tasks.priority import TaskPriority
from georg_task_manager.tasks.FaceFollow import FaceFollow#, GestureOfferCloseHand, GestureCloseHand, GestureOpenHand, GestureGreetPerson, GestureLookAt, GestureOfferHand, GesturePointTo
from georg_task_manager.tasks.GestureOfferCloseHand import GestureOfferCloseHand
from georg_task_manager.tasks.GreetPerson import GestureGreetPerson
from georg_task_manager.tasks.GoRest import GestureGoRest
from georg_task_manager.tasks.LookAt import GestureLookAt
from georg_task_manager.tasks.OfferHand import GestureOfferHand
from georg_task_manager.tasks.OpenHand import GestureOpenHand
from georg_task_manager.tasks.CloseHand import GestureCloseHand


def get_mission():
    print("[MISSION] Qualification started")

    return [

        # This mission is somehow started automatically right after building and upping the pkg_task_manager container

        # start vision models
        #StartFaceTracking(priority=TaskPriority.MID),

        #GestureLookAt(
        #    vx = 1000,
        #    vy = 200,
        #    vz = -200
        #),

        #GestureGreetPerson(
        #    vx = 1000,
        #    vy = 200,
        #    vz = -200,
        #    pib_side = "right",
        #    pib_mode = "wave",
        #    priority = TaskPriority.LOW
        #),

        #GestureLookAt(
        #    vx = 1000,
        #    vy = 0,
        #    vz = 150
        #),

        #GestureGoRest(
        #    pib_mode = "arms_down",
        #    priority = TaskPriority.LOW
        #),


        #GestureOfferCloseHand(
        #    pib_side = "left",
        #    pib_mode = "horizontal_hand",
        #    wait_time = 5.0,
        #    priority = TaskPriority.LOW
        #),

        #GestureOfferHand(
        #    pib_side = "left",
        #    pib_mode = "vertical_hand",
        #    priority = TaskPriority.LOW
        #),

        GestureCloseHand(
            pib_side = "left",
            priority = TaskPriority.LOW
        ),

        GestureOpenHand(
            pib_side = "left",
            priority = TaskPriority.LOW
        ),

        #GestureGoRest(
        #    pib_mode = "arms_down",
        #    priority = TaskPriority.LOW
        #),




        # start looking at person
        #FaceFollow(),

       
        # stop vision models
        #StopFaceTracking(priority=TaskPriority.MID),
    ]