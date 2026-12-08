"""Starts the topic example and the action example in the namespace /georg/examples."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from launch import LaunchDescription

PACKAGE = "examples"
NAMESPACE = "/georg/examples"
NODES = (
    ("grasp_hand_selector_node", "grasp_hand_selector"),
    ("countdown_server_node", "countdown_server"),
    ("countdown_client_node", "countdown_client"),
)


def generate_launch_description() -> LaunchDescription:
    """Creates one Node action per example node, all with config/params.yaml.

    Returns:
        The launch description.
    """
    params = str(Path(get_package_share_directory(PACKAGE)) / "config" / "params.yaml")
    return LaunchDescription(
        [
            Node(
                package=PACKAGE, executable=exe, name=name, namespace=NAMESPACE, parameters=[params]
            )
            for exe, name in NODES
        ]
    )
