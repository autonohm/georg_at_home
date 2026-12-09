"""Starts the task manager nodes in the robot namespace (gestures run in pkg_gestures)."""

import os

from launch.actions import DeclareLaunchArgument, GroupAction
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace


def generate_launch_description() -> LaunchDescription:
    """Creates task_manager and task_manager_bt under the namespace EDU_ROBOT_NAMESPACE.

    Returns:
        The launch description.
    """

    # robot namespace
    robot_namespace = LaunchConfiguration("robot_namespace")
    robot_namespace_arg = DeclareLaunchArgument(
        "robot_namespace", default_value=os.getenv("EDU_ROBOT_NAMESPACE", default="")
    )

    # Navigation

    # nav_module = Node(
    #    package="navigate_server",
    #    executable="navigate_action_server",
    #    name="nav_server",
    #    arguments=["--node-name", "nav_server",
    #                "--action-name", "/nav/navigate"],
    #    output="screen",
    # )
    #
    # drive_route_module = Node(
    #    package="drive_route_server",
    #    executable="drive_route_action_server",
    #    name="drive_route_action_server",
    #    output="screen",
    # )

    # Gestures

    # Listening / Speech

    # voice_module = Node(
    #    package="voice_assistant",
    #    executable="listen_action_server",
    #    name="listen_action_server",
    #    output="screen",
    # )

    # Task Manager

    task_manager_module = Node(
        package="georg_task_manager",
        executable="task_manager",
        name="task_manager",
        output="screen",
    )

    task_manager_bt_module = Node(
        package="georg_task_manager",
        executable="task_manager_bt",
        name="task_manager_bt",
        output="screen",
    )

    return LaunchDescription(
        [
            robot_namespace_arg,
            GroupAction(
                actions=[
                    PushRosNamespace(robot_namespace),
                    # nav_module,
                    # drive_route_module,
                    # voice_module ,
                    task_manager_module,
                    task_manager_bt_module,
                ]
            ),
        ]
    )
