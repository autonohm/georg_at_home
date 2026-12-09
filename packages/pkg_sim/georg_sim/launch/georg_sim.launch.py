"""Launch the drive simulator, head camera, perception and fake pib-backend for a world."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Load the simulator nodes with a shared world file and package parameters.

    The fake pib-backend runs in pib-backend's own domain, like the real one.

    Returns:
        Launch arguments and simulator nodes.
    """
    params = str(Path(get_package_share_directory("georg_sim")) / "config/params.yaml")
    shared = [params, {"map_file": LaunchConfiguration("map_file")}]
    return LaunchDescription(
        [
            DeclareLaunchArgument("map_file", default_value="/root/georg_maps/Arena.yaml"),
            DeclareLaunchArgument("simulator", default_value="sim2d", choices=["sim2d", "simmj"]),
            DeclareLaunchArgument("pib_backend_domain_id"),
            Node(
                package="georg_sim",
                executable=LaunchConfiguration("simulator"),
                parameters=shared,
                output="screen",
            ),
            Node(package="georg_sim", executable="sim_camera", parameters=shared, output="screen"),
            Node(
                package="georg_sim",
                executable="sim_perception",
                parameters=shared,
                output="screen",
            ),
            Node(
                package="georg_sim",
                executable="fake_pib_backend",
                parameters=[params],
                additional_env={"ROS_DOMAIN_ID": LaunchConfiguration("pib_backend_domain_id")},
                output="screen",
            ),
        ]
    )
