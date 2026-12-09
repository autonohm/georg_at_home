"""Starts the pib bridge with config/params.yaml; machine-specific values as launch arguments."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PACKAGE = "pib_bridge"
# per machine (.env): name, default (None = required), type
MACHINE_ARGS = (
    ("backend_domain_id", None, int),
    ("say_join", "true", bool),
    ("pose_enable", "false", bool),
)


def generate_launch_description() -> LaunchDescription:
    """Creates the bridge node; the machine arguments override params.yaml.

    Returns:
        The launch description.
    """
    params = str(Path(get_package_share_directory(PACKAGE)) / "config" / "params.yaml")
    overrides = {
        name: ParameterValue(LaunchConfiguration(name), value_type=kind)
        for name, _, kind in MACHINE_ARGS
    }
    return LaunchDescription(
        [DeclareLaunchArgument(name, default_value=default) for name, default, _ in MACHINE_ARGS]
        + [
            Node(
                package=PACKAGE,
                executable="pib_bridge_node",
                name="pib_bridge",
                parameters=[params, overrides],
                output="screen",
            )
        ]
    )
