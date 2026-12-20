"""Launch the simulated head camera and, if asked, the chest camera."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Start the camera nodes with the package parameters.

    Returns:
        Launch arguments and camera nodes.
    """
    params = str(Path(get_package_share_directory("sim_cameras")) / "config/params.yaml")
    shared = [params, {"map_file": LaunchConfiguration("map_file")}]
    return LaunchDescription(
        [
            DeclareLaunchArgument("map_file", default_value="/root/georg_maps/Arena.yaml"),
            DeclareLaunchArgument("chest_camera", default_value="false", choices=["true", "false"]),
            Node(
                package="sim_cameras", executable="sim_camera", parameters=shared, output="screen"
            ),
            Node(
                package="sim_cameras",
                executable="sim_camera",
                name="sim_chest_camera",
                parameters=shared,
                output="screen",
                condition=IfCondition(LaunchConfiguration("chest_camera")),
            ),
        ]
    )
