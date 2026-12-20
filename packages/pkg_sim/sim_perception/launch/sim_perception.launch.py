"""Launch the perception stand-in that answers from the sim's object list."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Start sim_perception with the package parameters.

    Returns:
        Launch argument and the node.
    """
    params = str(Path(get_package_share_directory("sim_perception")) / "config/params.yaml")
    return LaunchDescription(
        [
            DeclareLaunchArgument("map_file", default_value="/root/georg_maps/Arena.yaml"),
            Node(
                package="sim_perception",
                executable="sim_perception",
                parameters=[params, {"map_file": LaunchConfiguration("map_file")}],
                output="screen",
            ),
        ]
    )
