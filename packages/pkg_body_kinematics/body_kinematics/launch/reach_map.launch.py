"""Computes the reachability map of one arm with DLR-MO/reachability_map (markers in frame root).

The arm joints that are continuous in the URDF get the motor limits first: MoveIt cannot limit
continuous joints by configuration.
"""

from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.launch_context import LaunchContext
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from body_kinematics.core_urdf import bound_continuous, chain_joints

PACKAGE = "body_kinematics"


def _reach_map(context: LaunchContext) -> list[Node]:
    config = Path(get_package_share_directory(PACKAGE)) / "config"
    settings = yaml.safe_load((config / "reach_map.yaml").read_text(encoding="utf-8"))["reach_map"]
    side = LaunchConfiguration("side").perform(context)
    urdf = Path(settings["urdf_file"]).read_text(encoding="utf-8")
    joints = chain_joints(urdf, settings["base_link"], settings["tips"][side])
    urdf = bound_continuous(urdf, joints, *settings["motor_limits_rad"])
    arguments = [f"{side}_arm", str(settings["voxel_m"]), str(settings["step_deg"])]
    export = LaunchConfiguration("export_pcd").perform(context)
    if export:
        arguments += ["--export-pcd", export]
    description = {
        "robot_description": urdf,
        "robot_description_semantic": (config / "pib_arms.srdf").read_text(encoding="utf-8"),
    }
    return [
        Node(
            package="reachability_map_moveit",
            executable="reachability_map_moveit",
            arguments=arguments,
            parameters=[description],
            remappings=[("/reachability_map", f"/arm/reach_map_{side}")],
            output="screen",
        )
    ]


def generate_launch_description() -> LaunchDescription:
    """Declares side and export file and starts the map of that arm.

    Returns:
        The launch description.
    """
    return LaunchDescription(
        [
            DeclareLaunchArgument("side", default_value="right", choices=["right", "left"]),
            DeclareLaunchArgument("export_pcd", default_value="", description="PCD file or empty"),
            OpaqueFunction(function=_reach_map),
        ]
    )
