"""Launch the fake pib-backend in pib-backend's own domain, like the real one."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Start the fake pib-backend with the package parameters.

    Returns:
        Launch argument and the node.
    """
    params = str(Path(get_package_share_directory("sim_pib_backend")) / "config/params.yaml")
    return LaunchDescription(
        [
            DeclareLaunchArgument("pib_backend_domain_id"),
            Node(
                package="sim_pib_backend",
                executable="fake_pib_backend",
                parameters=[params],
                additional_env={"ROS_DOMAIN_ID": LaunchConfiguration("pib_backend_domain_id")},
                output="screen",
            ),
        ]
    )
