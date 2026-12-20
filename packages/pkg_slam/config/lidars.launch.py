"""Launch the two SICK lidars and the scan merger (run from this folder)."""

import pathlib

from launch.launch_description import LaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import ComposableNodeContainer, Node
from launch_ros.descriptions import ComposableNode


def generate_launch_description() -> LaunchDescription:
    """Start lidar1, lidar2 (sick_scan_xd) and the laser_scan_merger.

    Returns:
        The two lidar drivers and the merger container.
    """

    # robot_model = IncludeLaunchDescription(
    #     PathJoinSubstitution([ '.', 'xacro-robot-description.launch.py' ]),
    #     launch_arguments={
    #         'model': PathJoinSubstitution([ '.', 'parameters', 'bento-box-neo.urdf' ]),
    #     }.items()
    # )
    cwd_path = pathlib.Path(__file__).parent.resolve()
    #    launch_file_path = PathJoinSubstitution([sick_scan_pkg_prefix, 'launch', 'sick_tim_5xx.launch'])  # 'launch/sick_tim_5xx.launch')
    launch_file_path = PathJoinSubstitution(
        [cwd_path, "parameters", "sick_tim_5xx.launch"]
    )  # 'launch/sick_tim_5xx.launch')
    node_arguments = [launch_file_path]

    lidar1 = Node(
        package="sick_scan_xd",
        executable="sick_generic_caller",
        output="screen",
        arguments=[
            node_arguments,
            "hostname:=192.168.2.104",
            "frame_id:=laser1_frame",
            "tf_publish_rate:=0.0",
        ],
        namespace="lidar1",
        respawn=True,
    )

    lidar2 = Node(
        package="sick_scan_xd",
        executable="sick_generic_caller",
        output="screen",
        arguments=[
            node_arguments,
            "hostname:=192.168.2.144",
            "frame_id:=laser2_frame",
            "tf_publish_rate:=0.0",
        ],
        namespace="lidar2",
        respawn=True,
    )

    scan_merger = ComposableNodeContainer(
        package="rclcpp_components",
        executable="component_container",
        name="component_manager_node",
        namespace="",
        composable_node_descriptions=[
            ComposableNode(
                package="laser_scan_merger",
                plugin="util::LaserScanMerger",
                name="laser_scan_merger_node",
                parameters=[PathJoinSubstitution(["parameters", "scan_merger.yaml"])],
            )
        ],
        output="screen",
    )

    return LaunchDescription(
        [
            lidar1,
            lidar2,
            scan_merger,
        ]
    )
