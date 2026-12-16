"""Starts the drive chain: joystick and Nav2 → twist_mux → twist_limiter → EduArt driver.

The EduArt driver (edu_robot) runs only on the robot; in the sim the simulator reads /cmd_vel.
"""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import UnlessCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

PACKAGE = "drive"


def generate_launch_description() -> LaunchDescription:
    """Creates the drive nodes, all with config/params.yaml or EduArt's own files.

    Returns:
        The launch description.
    """
    config = Path(get_package_share_directory(PACKAGE)) / "config"
    params = str(config / "params.yaml")
    sim_time = {"use_sim_time": LaunchConfiguration("sim_mode")}
    screen = {"output": "screen", "emulate_tty": True}
    nodes = [
        Node(
            **screen,
            package=PACKAGE,
            executable="joy_idle_filter_node",
            parameters=[sim_time],
            remappings=[
                ("joy_idle_filter/in", "cmd_vel/teleop_raw"),
                ("joy_idle_filter/out", "cmd_vel/teleop"),
            ],
        ),
        Node(
            **screen,
            package=PACKAGE,
            executable="twist_limiter_node",
            parameters=[params, sim_time],
            remappings=[("twist_limiter/in", "cmd_vel/limiter"), ("twist_limiter/out", "cmd_vel")],
        ),
        Node(
            **screen,
            package="twist_mux",
            executable="twist_mux",
            parameters=[params, sim_time],
            remappings=[("cmd_vel_out", "cmd_vel/limiter")],
        ),
        Node(
            **screen,
            package="twist_mux",
            executable="twist_marker",
            parameters=[params, sim_time],
            remappings=[("/twist", "cmd_vel/limiter")],
        ),
        Node(**screen, package="joy_linux", executable="joy_linux_node", parameters=[params]),
        Node(
            **screen,
            package="edu_robot_control",
            executable="remote_control",
            parameters=[str(config / "edu_robot_controller.yaml")],
            remappings=[("cmd_vel", "cmd_vel/teleop_raw")],
        ),
        Node(
            **screen,
            package="edu_robot",
            executable="thn-georg-bot",
            name="thn_georg_bot",
            parameters=[str(config / "edu_robot.yaml")],
            remappings=[("odometry", "odom/wheel")],
            condition=UnlessCondition(LaunchConfiguration("sim_mode")),
        ),
    ]
    return LaunchDescription([DeclareLaunchArgument("sim_mode", default_value="false"), *nodes])
