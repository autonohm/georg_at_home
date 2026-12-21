"""The pib-backend side of the bridge and waiting for its answers.

- Backend: node in the pib-backend domain with its speech, audio and joint clients
- WaitResult / wait_for: waits for a future with a timeout, stops early on cancel
- finish / cancel_requested / accept_cancel: small helpers for the action servers
"""
#question: backend a bit verwirrend generell zudem wir haben für die sm ja das pib fake backend wie ist das aber das repo ist doch öffentlich ergo könten wir ds dann nicht wirklich gleich immer das richtige ansprechen und so auch für die sim testen idee wieder wir gaukeln ja wirklich vor ergo halt sim world auch wieder ins pib_backend ?

import threading
from enum import Enum
from typing import Callable

from datatypes.action import RecordAudio
from datatypes.srv import ApplyJointTrajectory, PlayAudioFromSpeech
from rclpy.action import ActionClient, CancelResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.context import Context
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.task import Future
from std_msgs.msg import Bool

NODE_NAME = "georg_pib_bridge"
POLL_PERIOD_S = 0.05
QUEUE_SIZE = 10


class WaitResult(Enum):
    """How waiting for a future ended."""

    DONE = "done"
    CANCELED = "canceled"
    TIMEOUT = "timeout"


class Backend(Node):
    """Node in the pib-backend domain: clients for speech, recording and joints."""

    def __init__(self, context: Context, doorbell_topic: str) -> None:
        """Creates the clients and, if given, the doorbell subscription.

        Args:
            context: ROS context initialised with the pib-backend domain id.
            doorbell_topic: std_msgs/Bool topic of a doorbell; empty = no doorbell.
        """
        super().__init__(NODE_NAME, context=context)
        group = ReentrantCallbackGroup()
        # absolute names: these are pib-backend's interfaces, not ours
        self.say = self.create_client(
            PlayAudioFromSpeech, "/play_audio_from_speech", callback_group=group
        )
        self.record = ActionClient(self, RecordAudio, "/record_audio", callback_group=group)
        # through pkg_safety's joint gate: moves only while the operator holds enable
        self.joints = self.create_client(
            ApplyJointTrajectory, "safety/apply_joint_trajectory", callback_group=group
        )
        self._lock = threading.Lock()
        self._doorbell_waiters: list[Future] = []
        if doorbell_topic:
            self.create_subscription(
                Bool, doorbell_topic, self.on_doorbell, QUEUE_SIZE, callback_group=group
            )

    def on_doorbell(self, msg: Bool) -> None:
        """Completes every future that waits for the next ring.

        Args:
            msg: True while the doorbell rings.
        """
        if not msg.data:
            return
        with self._lock:
            waiters, self._doorbell_waiters = self._doorbell_waiters, []
        for waiter in waiters:
            waiter.set_result(True)

    def next_doorbell(self) -> Future:
        """Returns a future that completes at the next ring of the doorbell.

        Returns:
            Future with result True; never completes without a doorbell topic.
        """
        waiter = Future()
        with self._lock:
            self._doorbell_waiters.append(waiter)
        return waiter


def wait_for(
    future: Future, node: Node, timeout_s: float, canceled: Callable[[], bool]
) -> WaitResult:
    """Waits for a future that another executor completes.

    Runs inside an action execute callback on a MultiThreadedExecutor: only this worker
    thread waits, the executors of both domains keep spinning.

    Args:
        future: Future to wait for.
        node: Node whose clock measures the timeout.
        timeout_s: Longest time to wait, in seconds.
        canceled: Returns True once the waiting goal should stop.

    Returns:
        DONE when the future completed, CANCELED or TIMEOUT otherwise.
    """
    done = threading.Event()
    future.add_done_callback(lambda _future: done.set())
    deadline = node.get_clock().now() + Duration(seconds=timeout_s)
    while not done.wait(POLL_PERIOD_S):
        if canceled():
            return WaitResult.CANCELED
        if node.get_clock().now() > deadline:
            return WaitResult.TIMEOUT
    return WaitResult.DONE


def finish(goal_handle: ServerGoalHandle, outcome: WaitResult) -> None:
    """Ends a goal according to how waiting ended.

    Args:
        goal_handle: Goal to end.
        outcome: DONE succeeds, CANCELED cancels, TIMEOUT aborts.
    """
    if outcome is WaitResult.DONE:
        goal_handle.succeed()
    elif outcome is WaitResult.CANCELED:
        goal_handle.canceled()
    else:
        goal_handle.abort()


def cancel_requested(goal_handle: ServerGoalHandle) -> Callable[[], bool]:
    """Returns a check for wait_for whether the client asked to cancel the goal.

    Args:
        goal_handle: Goal to watch.

    Returns:
        Function that returns True once cancel is requested.
    """
    return lambda: goal_handle.is_cancel_requested


def accept_cancel(_goal_handle: ServerGoalHandle) -> CancelResponse:
    """Accepts every cancel request; the execute callbacks stop at their next check.

    Returns:
        ACCEPT.
    """
    return CancelResponse.ACCEPT
