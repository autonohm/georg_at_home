"""Starts the gesture server, moved 1:1 from pkg_task_manager/config/task_manager.launch.py."""

from launch.launch_description import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Creates the gesture action server.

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
        ]
    )
