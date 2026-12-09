#!/usr/bin/env python3
"""Stand-in for pib-backend's speech in the simulation, served in its own ROS domain.

pkg_pib_bridge talks to it exactly like to the real pib-backend: speaking only logs and
publishes the text, a recording answers with the next scripted reply.

- FakePibBackend: serves /play_audio_from_speech and /record_audio
- main: starts the node
"""

from datatypes.action import RecordAudio
from datatypes.srv import PlayAudioFromSpeech
from rclpy.action import ActionServer
from rclpy.action.server import ServerGoalHandle
from rclpy.node import Node
from std_msgs.msg import String

from georg_sim.sim2d_node import run_node

NODE_NAME = "fake_pib_backend"
QUEUE_SIZE = 10


class FakePibBackend(Node):
    """Speech services of pib-backend without audio."""

    def __init__(self) -> None:
        """Reads the scripted replies and creates the speech interfaces."""
        super().__init__(NODE_NAME)
        self.replies = list(self.declare_parameter("listen_replies", [""]).value)
        self.next_reply = 0
        # absolute names: the interfaces of pib-backend
        self.spoken_pub = self.create_publisher(String, "/fake_pib_backend/spoken", QUEUE_SIZE)
        self.heard_pub = self.create_publisher(String, "/fake_pib_backend/heard", QUEUE_SIZE)
        self.say_service = self.create_service(
            PlayAudioFromSpeech, "/play_audio_from_speech", self.on_speak
        )
        self.record_server = ActionServer(self, RecordAudio, "/record_audio", self.on_record)

    def on_speak(
        self, request: PlayAudioFromSpeech.Request, response: PlayAudioFromSpeech.Response
    ) -> PlayAudioFromSpeech.Response:
        """Logs and publishes the text instead of playing it.

        Args:
            request: Text, voice and language.
            response: Empty response.

        Returns:
            The empty response, at once.
        """
        self.get_logger().info(f"speak [{request.language}/{request.gender}]: {request.speech}")
        self.spoken_pub.publish(String(data=request.speech))
        return response

    def on_record(self, goal_handle: ServerGoalHandle) -> RecordAudio.Result:
        """Answers a recording with the next scripted reply (cycling).

        Args:
            goal_handle: Recording goal; its silence settings are ignored.

        Returns:
            Result with the reply as transcribed text.
        """
        reply = self.replies[self.next_reply % len(self.replies)]
        self.next_reply += 1
        self.get_logger().info(f"heard (scripted): {reply!r}")
        self.heard_pub.publish(String(data=reply))
        goal_handle.succeed()
        return RecordAudio.Result(transcribed_text=reply)


def main() -> None:
    """Runs the fake pib-backend until shutdown."""
    run_node(FakePibBackend)


if __name__ == "__main__":
    main()
