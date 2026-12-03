from .base import BaseTask
from .timeout_watcher import wait_for_action_result
from .priority import TaskPriority
from pib_facefollow_action.action import PibFaceFollowInterface


class FaceFollow(BaseTask):

    def __init__(
        self,
        priority=TaskPriority.MID
    ):
        super().__init__("face_follow", priority)

    async def run(self, robot, state):

        print("[TASK] FaceFollow started")

        if getattr(state, "abort_requested", False):
            return False

        client = robot.face_follow_client

        print("[DEBUG] Face follow server ready:",
              client.server_is_ready())

        goal_msg = PibFaceFollowInterface.Goal()

        goal_msg.use_yunet = True
        goal_msg.no_tilt = False
        goal_msg.gain = 0.3
        goal_msg.return_home = True

        state.is_following_face = True

        try:
            print("[TASK] Sending face follow goal")

            result = await wait_for_action_result(
                client,
                goal_msg,
                timeout=30.0,
                abort_check=lambda: getattr(
                    state, "abort_requested", False
                )
            )

            if result is None:
                print("[TASK] FaceFollow: No result")
                return False

            print("[DEBUG] FaceFollow success:", result.success)
            print("[DEBUG] FaceFollow message:", result.message)

            if not result.success:
                return False

            print("[TASK] FaceFollow finished successfully")
            return True

        except Exception as exc:
            print(f"[TASK] FaceFollow exception: {exc}")
            return False

        finally:
            state.is_following_face = False