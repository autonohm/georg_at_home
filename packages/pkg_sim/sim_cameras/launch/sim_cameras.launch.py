"""Launch the cameras of the camera list that GEORG_CAMERAS picks, none with GEORG_CAMERA=off."""

from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.launch_context import LaunchContext
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Declare the arguments; the camera nodes follow from them.

    Returns:
        Launch arguments and the camera nodes.
    """
    return LaunchDescription(
        [
            DeclareLaunchArgument("map_file", default_value="/root/georg_maps/Arena.yaml"),
            DeclareLaunchArgument("cameras", default_value="head,chest"),
            DeclareLaunchArgument(
                "camera", default_value="splat", choices=["splat", "engine", "off"]
            ),
            OpaqueFunction(function=_cameras),
        ]
    )


def _cameras(context: LaunchContext) -> list[Node]:
    """One node sim_<name>_camera per listed camera, with its section of config/params.yaml."""
    image = LaunchConfiguration("camera").perform(context)
    if image == "off":
        return []
    params = Path(get_package_share_directory("sim_cameras")) / "config/params.yaml"
    sections = yaml.safe_load(params.read_text(encoding="utf-8"))
    known = [key[4:-7] for key in sections if key.startswith("sim_") and key.endswith("_camera")]
    names = [name for name in LaunchConfiguration("cameras").perform(context).split(",") if name]
    unknown = sorted(set(names) - set(known))
    if unknown:
        raise ValueError(f"GEORG_CAMERAS: no camera {unknown} in {params}; known: {known}")
    map_file = LaunchConfiguration("map_file").perform(context)
    return [
        Node(
            package="sim_cameras",
            executable="sim_camera",
            name=f"sim_{name}_camera",
            parameters=[str(params), {"map_file": map_file, "image": image}],
            output="screen",
        )
        for name in names
    ]
