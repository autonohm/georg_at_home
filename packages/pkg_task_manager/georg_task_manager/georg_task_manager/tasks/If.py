import inspect

from .base import BaseTask


class If(BaseTask):
    """Conditional branch inside a mission list.

    cond(state) is evaluated when the task is reached (not when the mission is
    built), so it can use results of earlier tasks. The chosen branch is
    inserted in front of the remaining queue by the TaskManager.
    Branches may contain further If tasks.

    Example:
        If(lambda s: s.listening_for == "DOORBELL",
           then=[Gesture("greet_person", -1000.0, 0.0, 100.0)],
           otherwise=[ReturnToIdle()])
    """

    def __init__(self, cond, then, otherwise=(), name="If"):
        super().__init__(name)
        self.cond = cond
        self.then = list(then)
        self.otherwise = list(otherwise)
        self.branch = []

    async def run(self, robot, state):
        value = self.cond(state)
        if inspect.isawaitable(value):
            value = await value
        self.branch = self.then if value else self.otherwise
        print(f"[IF] {self.name}: {'then' if value else 'otherwise'} "
              f"({len(self.branch)} tasks)")
        return True
