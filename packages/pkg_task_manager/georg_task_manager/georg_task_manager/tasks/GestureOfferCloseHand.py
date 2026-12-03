import asyncio

from .base import BaseTask
from .priority import TaskPriority
from .OfferHand import GestureOfferHand
from .CloseHand import GestureCloseHand


class GestureOfferCloseHand(BaseTask):

    def __init__(
        self,
        pib_side,
        pib_mode,
        wait_time,
        priority
    ):
        super().__init__("offer_and_close_hand", priority)

        self.pib_side = pib_side
        self.pib_mode = pib_mode
        self.wait_time = wait_time

    async def run(self, robot, state):

        print("[TASK] OfferCloseHand started")

        abort = lambda: getattr(state, "abort_requested", False)

        # 1. Offer hand
        print("[TASK] Sending offer hand")

        offer = GestureOfferHand(
            pib_side=self.pib_side,
            pib_mode=self.pib_mode,
            priority=self.priority
        )

        success = await offer.run(robot, state)

        if not success:
            print("[TASK] Offer hand failed")
            return False

        print("[TASK] Offer hand successful")

        # 2. Wait
        for _ in range(int(self.wait_time * 10)):
            if abort():
                print("[TASK] Aborted during waiting")
                return False

            await asyncio.sleep(0.1)

        # 3. Close hand
        if abort():
            return False

        print("[TASK] Sending close hand")

        close = GestureCloseHand(
            pib_side=self.pib_side,
            priority=self.priority
        )

        success = await close.run(robot, state)

        if not success:
            print("[TASK] Close hand failed")
            return False

        print("[TASK] OfferCloseHand finished successfully")

        return True