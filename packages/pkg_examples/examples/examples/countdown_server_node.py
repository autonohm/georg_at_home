#!/usr/bin/env python3
"""Action server example: counts down one step per period and can be canceled at any step.

- CountdownServer: offers the action `countdown` (georg_examples_msgs/Countdown)
- main: starts the node
"""

from georg_examples_msgs.action import Countdown
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.node import Node
from rclpy.task import Future

from examples.core import countdown, is_valid_start
from examples.spin import spin_until_shutdown

NODE_NAME = "countdown_server"
ACTION_NAME = "countdown"  # relative: the launch file sets the namespace
DEFAULT_PERIOD_S = 1.0  # overridden by config/params.yaml
DEFAULT_MAX_START = 10


class CountdownServer(Node):
    """Connects core.countdown to the Countdown action."""

    def __init__(self) -> None:
        """Reads parameters and creates the action server."""
        super().__init__(NODE_NAME)
        self.period_s = self.declare_parameter("period_s", DEFAULT_PERIOD_S).value
        self.max_start = self.declare_parameter("max_start", DEFAULT_MAX_START).value
        self._server = ActionServer(
            self,
            Countdown,
            ACTION_NAME,
            execute_callback=self.on_execute,
            goal_callback=self.on_goal,
            cancel_callback=self.on_cancel,
        )

    def on_goal(self, goal: Countdown.Goal) -> GoalResponse:
        """Accepts a goal only if its start value is allowed.

        Args:
            goal: Requested countdown.

        Returns:
            ACCEPT or REJECT.
        """
        if not is_valid_start(goal.start, self.max_start):
            self.get_logger().warn(f"Rejected start={goal.start} (allowed 1..{self.max_start})")
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def on_cancel(self, _goal_handle: ServerGoalHandle) -> CancelResponse:
        """Accepts every cancel request for any goal; on_execute stops at the next step.

        Returns:
            ACCEPT (rclpy rejects cancel requests by default).
        """
        return CancelResponse.ACCEPT

    async def on_execute(self, goal_handle: ServerGoalHandle) -> Countdown.Result:
        """Reports each value as feedback and waits one period in between, without blocking.

        Args:
            goal_handle: Accepted goal.

        Returns:
            The value reached: 0 when finished, the last value when canceled.
        """
        for remaining in countdown(goal_handle.request.start):
            if not goal_handle.is_cancel_requested:
                goal_handle.publish_feedback(Countdown.Feedback(remaining=remaining))
                await self._wait_one_period()
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                self.get_logger().info(f"Canceled at {remaining}")
                return Countdown.Result(remaining=remaining)
        goal_handle.succeed()
        return Countdown.Result(remaining=0)

    async def _wait_one_period(self) -> None:
        """Waits one period on the node clock, so it respects use_sim_time."""
        elapsed = Future()
        timer = self.create_timer(self.period_s, lambda: elapsed.set_result(True))
        await elapsed
        self.destroy_timer(timer)


def main() -> None:
    """Starts the node."""
    spin_until_shutdown(CountdownServer)


if __name__ == "__main__":
    main()
