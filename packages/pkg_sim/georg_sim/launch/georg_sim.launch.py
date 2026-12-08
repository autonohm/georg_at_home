"""Launch the drive simulator and head camera for the selected world."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from launch import LaunchDescription


def generate_launch_description() -> LaunchDescription:
    """Load both nodes with a shared world file and package parameters.

    Returns:
        Launch arguments and simulator nodes.
    """
    params = str(Path(get_package_share_directory("georg_sim")) / "config/params.yaml")
    shared = [params, {"map_file": LaunchConfiguration("map_file")}]
    return LaunchDescription(
        [
            DeclareLaunchArgument("map_file", default_value="/root/georg_maps/Arena.yaml"),
            DeclareLaunchArgument("simulator", default_value="sim2d", choices=["sim2d", "simmj"]),
            Node(
                package="georg_sim",
                executable=LaunchConfiguration("simulator"),
                parameters=shared,
                output="screen",
            ),
            Node(package="georg_sim", executable="sim_camera", parameters=shared, output="screen"),
        ]
    )
