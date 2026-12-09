"""Starts the gesture and face follow action servers (both idle until a goal arrives)."""

from launch.launch_description import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Creates the gesture and face follow action servers.

    Returns:
        The launch description.
    """
    return LaunchDescription(
        [
            Node(
                package="pib_gestures_action",
                executable="pib_gestures_server.py",
                name="pib_gestures_server",
                output="screen",
            ),
            Node(
                package="pib_facefollow_action",
                executable="pib_facefollow_server.py",
                output="screen",
            ),
        ]
    )
