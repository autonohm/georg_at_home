"""Launch the simulator engine: drive, lidars and objects of one world."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import EqualsSubstitution, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Start the engine node, for sim2d also its object list, with the package parameters.

    Returns:
        Launch arguments and engine nodes.
    """
    params = str(Path(get_package_share_directory("sim_engine_mujoco")) / "config/params.yaml")
    shared = [params, {"map_file": LaunchConfiguration("map_file")}]
    return LaunchDescription(
        [
            DeclareLaunchArgument("map_file", default_value="/root/georg_maps/Arena.yaml"),
            DeclareLaunchArgument("simulator", default_value="sim2d", choices=["sim2d", "mujoco"]),
            Node(
                package="sim_engine_mujoco",
                executable=LaunchConfiguration("simulator"),
                parameters=shared,
                output="screen",
            ),
            Node(
                package="sim_engine_mujoco",
                executable="sim_objects",
                parameters=shared,
                # the MuJoCo engine keeps the objects itself: they move in its physics
                condition=IfCondition(
                    EqualsSubstitution(LaunchConfiguration("simulator"), "sim2d")
                ),
                output="screen",
            ),
        ]
    )
