"""Launch SLAM and the lidars of Georg (run from this folder)."""

from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription, LogInfo
from launch.conditions import IfCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import PushRosNamespace


def generate_launch_description() -> LaunchDescription:
    """Include slam.launch.py and lidars.launch.py in the robot namespace.

    Returns:
        SLAM and lidars, with the launch arguments robot_namespace and sim_mode.
    """
    robot_namespace = LaunchConfiguration("robot_namespace")
    sim_mode = LaunchConfiguration("sim_mode")

    slam = IncludeLaunchDescription(
        "slam.launch.py",
    )

    # in sim_mode only the two lidar drivers are off; the merger runs as on the robot
    lidars = IncludeLaunchDescription(
        "lidars.launch.py",
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "robot_namespace", default_value="", description="set namespace for robot nodes"
            ),
            DeclareLaunchArgument("sim_mode", default_value="false"),
            LogInfo(msg="\033[96;1;4msim mode active\033[0m", condition=IfCondition(sim_mode)),
            GroupAction(
                actions=[
                    PushRosNamespace(robot_namespace),
                    slam,
                    lidars,
                ]
            ),
        ]
    )
