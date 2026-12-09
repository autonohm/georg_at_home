"""Speech settings and recording speech with pib-backend's /record_audio.

- SpeechSettings: voice and recording settings sent to pib-backend
- listen_for_speech: records one utterance and returns its transcript
"""

from dataclasses import dataclass

from datatypes.action import RecordAudio
from georg_speech_msgs.action import Listen
from rclpy.action.server import ServerGoalHandle
from rclpy.node import Node

from pib_bridge.backend import Backend, WaitResult, cancel_requested, finish, wait_for

SERVICE_WAIT_S = 3.0
SPEECH_WAIT_S = 8.0  # silence before speech, when the goal gives none
STT_MARGIN_S = 40.0  # speech may start late and last a while, then speech-to-text


@dataclass(frozen=True)
class SpeechSettings:
    """Voice and recording settings sent to pib-backend."""

    gender: str  # voice of pib-backend, e.g. "M1"
    language: str  # e.g. "de"
    say_join: bool  # wait until spoken; False only without a loudspeaker
    say_timeout_s: float
    silent_after_s: float  # pause after speech that ends a recording
    stt_engine: str  # speech-to-text engine of pib-backend


def listen_for_speech(
    node: Node, backend: Backend, goal_handle: ServerGoalHandle, settings: SpeechSettings
) -> Listen.Result:
    """Records one utterance with /record_audio and ends the goal.

    Args:
        node: Bridge node; its clock measures the timeouts, its logger reports.
        backend: Node in the pib-backend domain with the recording client.
        goal_handle: Listen goal in SPEECH mode; timeout_sec = silence before speech (0 = default).
        settings: Recording settings.

    Returns:
        Result: detected is True if pib-backend understood any text, with the transcript.
    """
    result = Listen.Result()
    if not backend.record.wait_for_server(timeout_sec=SERVICE_WAIT_S):
        node.get_logger().error("/record_audio of pib-backend not available")
        goal_handle.abort()
        return result
    wait_s = goal_handle.request.timeout_sec or SPEECH_WAIT_S
    recording = RecordAudio.Goal(
        max_silent_seconds_before=float(wait_s),
        max_silent_seconds_after=float(settings.silent_after_s),
        stt_engine=settings.stt_engine,
    )
    sent = backend.record.send_goal_async(recording)
    outcome = wait_for(sent, node, SERVICE_WAIT_S, cancel_requested(goal_handle))
    if outcome is not WaitResult.DONE or not sent.result().accepted:
        finish(goal_handle, WaitResult.TIMEOUT if outcome is WaitResult.DONE else outcome)
        return result
    transcript = sent.result().get_result_async()
    outcome = wait_for(transcript, node, wait_s + STT_MARGIN_S, cancel_requested(goal_handle))
    if outcome is not WaitResult.DONE:
        sent.result().cancel_goal_async()
        finish(goal_handle, outcome)
        return result
    result.transcript = transcript.result().result.transcribed_text.strip()
    result.detected = bool(result.transcript)
    result.confidence = 1.0 if result.detected else 0.0
    node.get_logger().info(f"heard: {result.transcript!r}")
    goal_handle.succeed()
    return result
