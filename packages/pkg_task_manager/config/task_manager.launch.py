"""Starts the task manager node in the robot namespace (gestures run in pkg_gestures)."""

import os

from launch.actions import DeclareLaunchArgument, GroupAction
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace


def generate_launch_description() -> LaunchDescription:
    """Creates task_manager under the namespace EDU_ROBOT_NAMESPACE.

    Returns:
        The launch description.
    """

    # robot namespace
    robot_namespace = LaunchConfiguration("robot_namespace")
    robot_namespace_arg = DeclareLaunchArgument(
        "robot_namespace", default_value=os.getenv("EDU_ROBOT_NAMESPACE", default="")
    )

    # Task Manager

    task_manager_module = Node(
        package="georg_task_manager",
        executable="task_manager",
        name="task_manager",
        output="screen",
    )

    return LaunchDescription(
        [
            robot_namespace_arg,
            GroupAction(
                actions=[
                    PushRosNamespace(robot_namespace),
                    task_manager_module,
                ]
            ),
        ]
    )
