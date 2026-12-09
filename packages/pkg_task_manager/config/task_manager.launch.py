"""Starts the task manager node with params.yaml in the robot namespace."""

import os
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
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
    world_file_arg = DeclareLaunchArgument("world_file", default_value="/maps/Arena.yaml")
    share = Path(get_package_share_directory("georg_task_manager"))

    # Task Manager

    task_manager_module = Node(
        package="georg_task_manager",
        executable="task_manager",
        name="task_manager",
        output="screen",
        parameters=[
            str(share / "config" / "params.yaml"),
            {
                "use_sim_time": ParameterValue(use_sim_time, value_type=bool),
                "world_file": LaunchConfiguration("world_file"),
            },
        ],
    )

    return LaunchDescription(
        [
            robot_namespace_arg,
            use_sim_time_arg,
            world_file_arg,
            GroupAction(
                actions=[
                    PushRosNamespace(robot_namespace),
                    task_manager_module,
                ]
            ),
        ]
    )
