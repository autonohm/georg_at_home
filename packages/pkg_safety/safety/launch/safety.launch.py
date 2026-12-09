"""Starts the motion gate with config/params.yaml; auto_approve comes from the profile."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PACKAGE = "safety"


def generate_launch_description() -> LaunchDescription:
    """Creates the motion gate node; auto_approve overrides params.yaml.

    Returns:
        The launch description.
    """
    params = str(Path(get_package_share_directory(PACKAGE)) / "config" / "params.yaml")
    auto_approve = ParameterValue(LaunchConfiguration("auto_approve"), value_type=bool)
    return LaunchDescription(
        [
            DeclareLaunchArgument("auto_approve", default_value="false"),
            Node(
                package=PACKAGE,
                executable="motion_gate_node",
                name="motion_gate",
                parameters=[params, {"auto_approve": auto_approve}],
                output="screen",
            ),
        ]
    )
