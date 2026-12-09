"""Starts the task manager node in the robot namespace (gestures run in pkg_gestures)."""

import os

from launch.actions import DeclareLaunchArgument, GroupAction
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace
from launch_ros.parameter_descriptions import ParameterValue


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
    use_sim_time = LaunchConfiguration("use_sim_time")
    use_sim_time_arg = DeclareLaunchArgument("use_sim_time", default_value="false")

    # Task Manager

    task_manager_module = Node(
        package="georg_task_manager",
        executable="task_manager",
        name="task_manager",
        output="screen",
        parameters=[{"use_sim_time": ParameterValue(use_sim_time, value_type=bool)}],
    )

    return LaunchDescription(
        [
            robot_namespace_arg,
            use_sim_time_arg,
            GroupAction(
                actions=[
                    PushRosNamespace(robot_namespace),
                    task_manager_module,
                ]
            ),
        ]
    )
