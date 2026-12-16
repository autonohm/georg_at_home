"""Starts yolo_ros with our model, the JPEG-to-raw republisher (sim), the perception adapter and the scene description."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PACKAGE = "object_detection"
COLOR_TOPIC = "/chest_camera/color/image_raw"  # input of yolo_ros, config/yolo.yaml


def generate_launch_description() -> LaunchDescription:
    """Creates the detector, the optional republisher and the adapter; use_sim_time from the profile.

    Returns:
        The launch description.
    """
    config = Path(get_package_share_directory(PACKAGE)) / "config"
    params = str(config / "params.yaml")
    sim_time = {
        "use_sim_time": ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool)
    }
    return LaunchDescription(
        [
            DeclareLaunchArgument("use_sim_time", default_value="false"),
            DeclareLaunchArgument(
                "republish_compressed",
                default_value="true",
                choices=["true", "false"],
                description="true when the camera sends only JPEG (sim chest camera)",
            ),
            Node(
                package="yolo_ros",
                executable="yolo_node",
                name="yolo_node",
                namespace="yolo",
                parameters=[str(config / "yolo.yaml"), sim_time],
                output="screen",
            ),
            Node(
                package="image_transport",
                executable="republish",
                name="chest_republish",
                parameters=[params, sim_time],
                remappings=[("in/compressed", f"{COLOR_TOPIC}/compressed"), ("out", COLOR_TOPIC)],
                condition=IfCondition(LaunchConfiguration("republish_compressed")),
            ),
            Node(
                package=PACKAGE,
                executable="scene_description_node",
                name="scene_description",
                parameters=[params, sim_time],
                output="screen",
            ),
            Node(
                package=PACKAGE,
                executable="object_detection_node",
                name="object_detection",
                parameters=[params, sim_time],
                output="screen",
            ),
        ]
    )
