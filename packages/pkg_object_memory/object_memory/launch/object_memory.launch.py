"""Starts the object memory with config/params.yaml; use_sim_time comes from the profile."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PACKAGE = "object_memory"


def generate_launch_description() -> LaunchDescription:
    """Creates the object memory node; use_sim_time overrides params.yaml.

    Returns:
        The launch description.
    """
    params = str(Path(get_package_share_directory(PACKAGE)) / "config" / "params.yaml")
    use_sim_time = ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool)
    return LaunchDescription(
        [
            DeclareLaunchArgument("use_sim_time", default_value="false"),
            Node(
                package=PACKAGE,
                executable="object_memory_node",
                name="object_memory",
                parameters=[params, {"use_sim_time": use_sim_time}],
                output="screen",
            ),
        ]
    )
