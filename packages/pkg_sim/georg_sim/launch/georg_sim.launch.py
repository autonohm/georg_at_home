"""Launch the drive simulator, cameras, perception and fake pib-backend for a world."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, LaunchConfigurationEquals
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
            DeclareLaunchArgument("chest_camera", default_value="false", choices=["true", "false"]),
            # camera: pkg_object_detection detects objects in the images instead
            DeclareLaunchArgument("perception", default_value="world", choices=["world", "camera"]),
            Node(
                package="georg_sim",
                executable=LaunchConfiguration("simulator"),
                parameters=shared,
                output="screen",
            ),
            Node(package="georg_sim", executable="sim_camera", parameters=shared, output="screen"),
            Node(
                package="georg_sim",
                executable="sim_camera",
                name="sim_chest_camera",
                parameters=shared,
                output="screen",
                condition=IfCondition(LaunchConfiguration("chest_camera")),
            ),
            Node(package="georg_sim", executable="sim_objects", parameters=shared, output="screen"),
            Node(
                package="georg_sim",
                executable="sim_perception",
                parameters=shared,
                output="screen",
                condition=LaunchConfigurationEquals("perception", "world"),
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
