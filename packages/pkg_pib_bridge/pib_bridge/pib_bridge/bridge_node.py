#!/usr/bin/env python3
"""Bridge between Georg's stack and pib-backend, with a fixed allowlist.

One process in two ROS domains: the stack (ROS_DOMAIN_ID) and pib-backend (parameter
backend_domain_id). Only speech crosses, and on the robot named poses - no drive commands,
no sensor data.

- PibBridge: actions speech/speak and audio/listen, pib/pose on the robot
- main: spins the stack domain here and the pib-backend domain in a thread
"""

import signal
import threading

import rclpy
from datatypes.srv import PlayAudioFromSpeech
from georg_speech_msgs.action import Listen, Speak
from rclpy.action import ActionServer
from rclpy.action.server import ServerGoalHandle
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.context import Context
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions

from pib_bridge.backend import (
    Backend,
    WaitResult,
    accept_cancel,
    cancel_requested,
    finish,
    wait_for,
)
from pib_bridge.pose_server import PoseServer, declare_pose_settings
from pib_bridge.speech import SpeechSettings, listen_for_speech

NODE_NAME = "pib_bridge"
SERVICE_WAIT_S = 3.0
DOORBELL_TIMEOUT_S = 60.0  # when the goal gives none
EXECUTOR_THREADS = 4  # execute callbacks wait on the other domain, each in its own thread
SPIN_PERIOD_S = 0.1


class PibBridge(Node):
    """Node in the stack domain: forwards speech goals to pib-backend."""

    def __init__(self, context: Context) -> None:
        """Reads the parameters and creates the speech action servers.

        Args:
            context: ROS context of the stack domain.
        """
        super().__init__(NODE_NAME, context=context)
        param = self.declare_parameter
        self.backend_domain_id = param("backend_domain_id", 0).value
        self.doorbell_topic = param("doorbell_topic", "").value
        self.speech = SpeechSettings(
            gender=param("default_gender", "M1").value,
            language=param("default_language", "de").value,
            say_join=param("say_join", True).value,
            say_timeout_s=param("say_timeout_s", 60.0).value,
            silent_after_s=param("listen_silent_after_s", 1.0).value,
            stt_engine=param("stt_engine", "local_whisper").value,
        )
        self.backend: Backend | None = None
        self.pose_server: PoseServer | None = None
        group = ReentrantCallbackGroup()
        self.speak_server = ActionServer(
            self,
            Speak,
            "speech/speak",
            self.on_speak,
            cancel_callback=accept_cancel,
            callback_group=group,
        )
        self.listen_server = ActionServer(
            self,
            Listen,
            "audio/listen",
            self.on_listen,
            cancel_callback=accept_cancel,
            callback_group=group,
        )

    def on_speak(self, goal_handle: ServerGoalHandle) -> Speak.Result:
        """Speaks the text with pib-backend's /play_audio_from_speech.

        Args:
            goal_handle: Goal with text, optional language and voice.

        Returns:
            Result with success and a message.
        """
        goal = goal_handle.request
        if not self.backend.say.wait_for_service(timeout_sec=SERVICE_WAIT_S):
            goal_handle.abort()
            return Speak.Result(message="/play_audio_from_speech not available")
        request = PlayAudioFromSpeech.Request(
            speech=goal.text,
            gender=goal.gender or self.speech.gender,
            language=goal.language or self.speech.language,
            join=self.speech.say_join,
        )
        future = self.backend.say.call_async(request)
        outcome = wait_for(future, self, self.speech.say_timeout_s, cancel_requested(goal_handle))
        finish(goal_handle, outcome)
        return Speak.Result(success=outcome is WaitResult.DONE, message=f"speak {outcome.value}")

    def on_listen(self, goal_handle: ServerGoalHandle) -> Listen.Result:
        """Waits for the doorbell or records and transcribes speech.

        Args:
            goal_handle: Goal with mode (DOORBELL or SPEECH) and timeout in s (0 = default).

        Returns:
            Result: detected, confidence and transcript (speech only).
        """
        if goal_handle.request.mode == Listen.Goal.MODE_SPEECH:
            return listen_for_speech(self, self.backend, goal_handle, self.speech)
        timeout_s = goal_handle.request.timeout_sec or DOORBELL_TIMEOUT_S
        ring = self.backend.next_doorbell()
        outcome = wait_for(ring, self, timeout_s, cancel_requested(goal_handle))
        # no ring within the timeout is an answer, not a failure
        finish(goal_handle, WaitResult.DONE if outcome is WaitResult.TIMEOUT else outcome)
        detected = outcome is WaitResult.DONE
        return Listen.Result(detected=detected, confidence=1.0 if detected else 0.0)

    def connect(self, backend: Backend) -> None:
        """Uses the pib-backend node; serves pib/pose if both share a domain (robot).

        Args:
            backend: Node in the pib-backend domain.
        """
        self.backend = backend
        if self.context.get_domain_id() == self.backend_domain_id:
            self.pose_server = PoseServer(self, backend, declare_pose_settings(self))


def _executor(node: Node, context: Context) -> MultiThreadedExecutor:
    executor = MultiThreadedExecutor(num_threads=EXECUTOR_THREADS, context=context)
    executor.add_node(node)
    return executor


def main() -> None:
    """Starts both domains and stops cleanly on SIGINT/SIGTERM (docker stop)."""
    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    stack_context, backend_context = Context(), Context()
    rclpy.init(context=stack_context, signal_handler_options=SignalHandlerOptions.NO)
    bridge = PibBridge(stack_context)
    # args=[]: the remappings of the launch file (__node:=pib_bridge) belong to the stack side
    rclpy.init(
        args=[],
        context=backend_context,
        domain_id=bridge.backend_domain_id,
        signal_handler_options=SignalHandlerOptions.NO,
    )
    backend = Backend(backend_context, bridge.doorbell_topic)
    bridge.connect(backend)
    bridge.get_logger().info(
        f"ready: stack domain {stack_context.get_domain_id()}, pib-backend domain "
        f"{bridge.backend_domain_id}, doorbell {bridge.doorbell_topic or 'none'}"
    )
    backend_executor = _executor(backend, backend_context)
    threading.Thread(target=backend_executor.spin, daemon=True).start()
    bridge_executor = _executor(bridge, stack_context)
    while not stop.is_set():
        bridge_executor.spin_once(timeout_sec=SPIN_PERIOD_S)
    for executor in (bridge_executor, backend_executor):
        executor.shutdown()
    rclpy.try_shutdown(context=stack_context)
    rclpy.try_shutdown(context=backend_context)


if __name__ == "__main__":
    main()
