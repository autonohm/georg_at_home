"""Drive to a pose in the map frame with Nav2 (action navigate_to_pose).

    NavigatePose(1.0, 0.0)          # 1 m along x of the start pose
    NavigatePose(0.0, 0.0, 90.0)    # to the start, turned by 90 degrees

x, y and yaw_deg may also be functions of state (like the text of Speak), evaluated when the
task runs, e.g. NavigatePose(lambda s: s.map_pose[0], lambda s: s.map_pose[1], 90.0).

The map frame is the SLAM map: its origin is where Georg was started. The task returns
True only when Nav2 reports that the goal was reached.
"""

import math

from . import nav2_go
from .base import BaseTask
from .priority import TaskPriority


def _value(v, state):
    return float(v(state) if callable(v) else v)


class NavigatePose(BaseTask):

    TIMEOUT_S = 180.0

    def __init__(self, x, y, yaw_deg=0.0,
                 priority: TaskPriority = TaskPriority.LOW, timeout_s: float = TIMEOUT_S):
        super().__init__("NavigatePose", priority)
        self.x = x
        self.y = y
        self.yaw_deg = yaw_deg
        self.timeout_s = timeout_s

    async def run(self, robot, state):
        try:
            x, y, yaw_deg = (_value(v, state) for v in (self.x, self.y, self.yaw_deg))
        except Exception as exc:
            print(f"[TASK] {self.name} FAILED: no goal ({exc!r})")
            return False

        target = f"({x:.2f}, {y:.2f}, {yaw_deg:.0f} deg)"
        print(f"[TASK] {self.name} started -> {target}")

        state.is_navigating = True
        try:
            ok = await nav2_go.nav2_go(
                robot.nav2_action_client,
                nav2_go.make_goal(x, y, math.radians(yaw_deg)),
                timeout=self.timeout_s,
                abort_check=lambda: getattr(state, "abort_requested", False),
            )
        finally:
            state.is_navigating = False

        print(f"[TASK] {self.name} {'reached' if ok else 'FAILED'} -> {target}")
        return ok
