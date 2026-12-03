# greet_guest.py
from .base import BaseTask
from .timeout_watcher import wait_for_action_result
from .priority import TaskPriority
from geometry_msgs.msg import Vector3
from pib_gestures_action.action import PibGesturesInterface


class GestureGoRest(BaseTask):

    def __init__(
        self,
        pib_mode: str = "None",
        priority: TaskPriority = TaskPriority.LOW
    ):
        
        super().__init__("go_rest", priority)
        self.mode = "go_rest"
        self.pib_mode = pib_mode

    async def run(self, robot, state):

        print(f"[TASK] Gesture {self.mode}: Started")

        goal_msg = PibGesturesInterface.Goal()
        goal_msg.pib_gesture = self.mode
        goal_msg.pib_mode = self.pib_mode
        goal_msg.pib_side = "none"
        goal_msg.pib_hand = "none"

        state.is_greeting_person = True

        result = await wait_for_action_result(
            robot.greet_action_client,
            goal_msg,
            timeout = 15.0,
            abort_check = lambda: getattr(state, "abort_requested", False),
        )

        state.is_greeting_person = False

        if result is None:
            print(f"[TASK] Gesture {self.mode}: REJECTED/TIMEOUT/ABORTED")
            return False

        if result.success != 0:
            print(f"[TASK] Gesture {self.mode}: FAILED")
            return False

        print(f"[TASK] Gesture {self.mode}: Finished successfully")
        return True