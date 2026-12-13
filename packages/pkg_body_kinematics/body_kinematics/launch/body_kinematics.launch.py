"""Starts the arm node (and the arm footprint for Nav2 if asked) with config/params.yaml."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PACKAGE = "body_kinematics"


def generate_launch_description() -> LaunchDescription:
    """Creates the arm node and, with footprint:=true, the footprint node; use_sim_time overrides params.yaml.

    Returns:
        The launch description.
    """
    params = str(Path(get_package_share_directory(PACKAGE)) / "config" / "params.yaml")
    use_sim_time = ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool)
    return LaunchDescription(
        [
            DeclareLaunchArgument("use_sim_time", default_value="false"),
            # off by default: with the arms out (all motors 0) Georg is 1.3 m wide for Nav2
            DeclareLaunchArgument("footprint", default_value="false"),
            Node(
                package=PACKAGE,
                executable="arm_node",
                name="arm",
                parameters=[params, {"use_sim_time": use_sim_time}],
                output="screen",
            ),
            Node(
                package=PACKAGE,
                executable="footprint_node",
                name="arm_footprint",
                parameters=[params, {"use_sim_time": use_sim_time}],
                output="screen",
                condition=IfCondition(LaunchConfiguration("footprint")),
            ),
        ]
    )
