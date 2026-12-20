"""Launch the two SICK lidars and the scan merger (run from this folder)."""

import pathlib

from launch.conditions import UnlessCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import ComposableNodeContainer, Node
from launch_ros.descriptions import ComposableNode


def generate_launch_description() -> LaunchDescription:
    """Start lidar1, lidar2 (sick_scan_xd, not in sim_mode) and the laser_scan_merger.

    Returns:
        The two lidar drivers and the merger container.
    """
    # sim_mode (from pkg_slam.launch.py): the simulation publishes lidar1/scan and lidar2/scan
    sim_mode = LaunchConfiguration("sim_mode")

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
        condition=UnlessCondition(sim_mode),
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
        condition=UnlessCondition(sim_mode),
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
                parameters=[
                    PathJoinSubstitution(["parameters", "scan_merger.yaml"]),
                    {"use_sim_time": sim_mode},
                ],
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
