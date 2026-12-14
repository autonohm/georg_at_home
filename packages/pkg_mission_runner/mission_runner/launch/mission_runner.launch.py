"""Launches the idle BehaviorTree.CPP runner."""

from os import getenv
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from launch import LaunchDescription


def generate_launch_description() -> LaunchDescription:
    """Load runner parameters and allow the caller to choose the ROS clock.

    Returns:
        Launch actions for the mission runner.
    """
    share = Path(get_package_share_directory("mission_runner"))
    return LaunchDescription(
        [
            DeclareLaunchArgument("use_sim_time", default_value="false"),
            DeclareLaunchArgument(
                "robot_namespace", default_value=getenv("EDU_ROBOT_NAMESPACE", "")
            ),
            Node(
                package="mission_runner",
                executable="mission_runner",
                namespace=LaunchConfiguration("robot_namespace"),
                parameters=[
                    str(share / "config" / "params.yaml"),
                    {"use_sim_time": LaunchConfiguration("use_sim_time")},
                ],
            ),
        ]
    )
