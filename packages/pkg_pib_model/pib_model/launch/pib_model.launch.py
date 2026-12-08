"""Launch the movable model with real or simulated motor state inputs."""

import os
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from launch import LaunchDescription


def generate_launch_description() -> LaunchDescription:
    """Load the installed model and select the joint state source.

    Returns:
        Launch actions for the model, state publisher and optional fake motors.
    """
    share = Path(get_package_share_directory("pib_model"))
    urdf = (share / "model/pib.urdf").read_text(encoding="utf-8")
    params = str(share / "config/params.yaml")
    simulated = os.environ.get("GEORG_PROFILE") == "sim"
    clock = {"use_sim_time": simulated}
    nodes = [
        Node(
            package="pib_model",
            executable="pib_model_node",
            parameters=[params, clock],
            output="screen",
        ),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            namespace="pib",
            parameters=[{"robot_description": urdf}, clock],
            output="screen",
        ),
    ]
    if simulated:
        nodes.append(
            Node(
                package="pib_model",
                executable="fake_pib_motors",
                parameters=[params, clock],
                output="screen",
            )
        )
    return LaunchDescription(nodes)
