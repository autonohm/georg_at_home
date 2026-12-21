"""Launch Georg's base model and the movable pib model with real or simulated motor state inputs."""

import os
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import IncludeLaunchDescription
from launch.launch_description import LaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Load the installed models and select the joint state source.

    Returns:
        Launch actions for Georg's base, the pib model, its state publisher and optional fake motors.
    """
    share = Path(get_package_share_directory("pib_model"))
    urdf = (share / "model/pib.urdf").read_text(encoding="utf-8")
    params = str(share / "config/params.yaml")
    base = Path(get_package_share_directory("georg_description")) / "launch/publish_urdf.launch.py"
    simulated = os.environ.get("GEORG_PROFILE") == "sim"
    # the MuJoCo engine simulates the motors itself, like pib-backend on the robot
    fake_motors = simulated and os.environ.get("GEORG_SIMULATOR", "sim2d") != "mujoco"
    clock = {"use_sim_time": simulated}
    actions = [
        # Georg's base (Sam's georg_description): robot_description and TF of the base
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(base)),
            launch_arguments={"use_sim_time": str(simulated).lower()}.items(),
        ),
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
    if fake_motors:
        actions.append(
            Node(
                package="pib_model",
                executable="fake_pib_motors",
                parameters=[params, clock],
                output="screen",
            )
        )
    return LaunchDescription(actions)
