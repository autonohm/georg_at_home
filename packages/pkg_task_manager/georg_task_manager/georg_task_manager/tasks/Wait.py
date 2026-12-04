import asyncio

from .base import BaseTask
from .priority import TaskPriority


class Wait(BaseTask):

    def __init__(
        self,
        wait_time,
        priority
    ):
        super().__init__("wait_time", priority)

        self.wait_time = wait_time

    async def run(self, robot, state):

        print("[TASK] Wait started")

        abort = lambda: getattr(state, "abort_requested", False)

        for _ in range(int(self.wait_time * 10)):
            if abort():
                print("[TASK] Aborted during waiting")
                return False

            await asyncio.sleep(0.1)


        print("[TASK] Wait finished successfully")

        return True