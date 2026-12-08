#!/usr/bin/env python3
"""Action client example: starts one countdown and cancels it after a delay if configured.

- CountdownClient: sends the goal as soon as the server is up, logs feedback and result
- main: starts the node
"""

from action_msgs.msg import GoalStatus
from georg_examples_msgs.action import Countdown
from rclpy.action import ActionClient
from rclpy.action.client import ClientGoalHandle
from rclpy.node import Node
from rclpy.task import Future

from examples.spin import spin_until_shutdown

NODE_NAME = "countdown_client"
ACTION_NAME = "countdown"
SERVER_POLL_S = 0.5
DEFAULT_START = 5  # overridden by config/params.yaml
DEFAULT_CANCEL_AFTER_S = 0.0  # 0 = never cancel
STATUS_NAMES = {
    GoalStatus.STATUS_SUCCEEDED: "succeeded",
    GoalStatus.STATUS_CANCELED: "canceled",
    GoalStatus.STATUS_ABORTED: "aborted",
}


class CountdownClient(Node):
    """Sends one Countdown goal and optionally cancels it."""

    def __init__(self) -> None:
        """Reads parameters and creates the action client and the start timer."""
        super().__init__(NODE_NAME)
        self.start = self.declare_parameter("start", DEFAULT_START).value
        self.cancel_after_s = self.declare_parameter("cancel_after_s", DEFAULT_CANCEL_AFTER_S).value
        self._client = ActionClient(self, Countdown, ACTION_NAME)
        self._goal_handle: ClientGoalHandle | None = None
        self._cancel_timer = None
        self._start_timer = self.create_timer(SERVER_POLL_S, self.on_start_timer)

    def on_start_timer(self) -> None:
        """Sends the goal once the server is available, without blocking the executor."""
        if not self._client.server_is_ready():
            self.get_logger().info("Waiting for server", throttle_duration_sec=5.0)
            return
        self.destroy_timer(self._start_timer)
        goal = Countdown.Goal(start=self.start)
        future = self._client.send_goal_async(goal, feedback_callback=self.on_feedback)
        future.add_done_callback(self.on_goal_response)

    def on_goal_response(self, future: Future) -> None:
        """Waits for the result of an accepted goal and arms the cancel timer.

        Args:
            future: Holds the goal handle from the server.
        """
        self._goal_handle = future.result()
        if not self._goal_handle.accepted:
            self.get_logger().warn(f"Goal start={self.start} rejected")
            return
        self.get_logger().info(f"Goal start={self.start} accepted")
        self._goal_handle.get_result_async().add_done_callback(self.on_result)
        if self.cancel_after_s > 0.0:
            self._cancel_timer = self.create_timer(self.cancel_after_s, self.on_cancel_timer)

    def on_feedback(self, msg: Countdown.Impl.FeedbackMessage) -> None:
        """Logs the current countdown value.

        Args:
            msg: Feedback message from the server.
        """
        self.get_logger().info(f"Remaining: {msg.feedback.remaining}")

    def on_cancel_timer(self) -> None:
        """Asks the server to cancel the running goal (one-shot)."""
        self.destroy_timer(self._cancel_timer)
        self.get_logger().info("Canceling goal")
        self._goal_handle.cancel_goal_async()

    def on_result(self, future: Future) -> None:
        """Logs how the goal ended.

        Args:
            future: Holds the result and final status.
        """
        response = future.result()
        if self._cancel_timer is not None:
            self.destroy_timer(self._cancel_timer)
        status = STATUS_NAMES.get(response.status, str(response.status))
        self.get_logger().info(f"Goal {status}, remaining={response.result.remaining}")


def main() -> None:
    """Starts the node."""
    spin_until_shutdown(CountdownClient)


if __name__ == "__main__":
    main()
