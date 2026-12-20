"""Launch slam_toolbox and rf2o laser odometry; sim_mode = simulated time (run from here).

Georg starts at the start marker of the world (map YAML, object of type sim_start), in the sim
and on the robot: rf2o begins its odometry there, so the SLAM map frame is the world frame and
the places of the map YAML fit. In the profile replay the recording brings its odometry.
"""

from pathlib import Path

import yaml
from launch.actions import ExecuteProcess, IncludeLaunchDescription, LogInfo, OpaqueFunction
from launch.conditions import LaunchConfigurationNotEquals
from launch.launch_context import LaunchContext
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

START_TOPIC = "slam/start_pose"  # init_pose_from_topic of rf2o_laser_odometry.yaml


def generate_launch_description() -> LaunchDescription:
    """Start rf2o (not in replay) and slam_toolbox in mapping mode, in sim_mode on simulated time.

    Returns:
        rf2o node, its start pose and slam_toolbox include, honouring sim_mode as use_sim_time.
    """
    sim_mode = LaunchConfiguration("sim_mode")
    live = LaunchConfigurationNotEquals("profile", "replay")
    rf2o_odom = Node(
        package="rf2o_laser_odometry",
        executable="rf2o_laser_odometry_node",
        # no name because rf2o is weird and registers 2 Nodes
        parameters=[
            {PathJoinSubstitution([".", "parameters", "rf2o_laser_odometry.yaml"])},
            {"use_sim_time": sim_mode},
        ],
        arguments=["--ros-args", "--log-level", "warn"],
        output="screen",
        emulate_tty=True,
        condition=live,
    )
    slam_toolbox = IncludeLaunchDescription(
        PathJoinSubstitution(
            [FindPackageShare("slam_toolbox"), "launch", "online_async_launch.py"]
        ),
        launch_arguments={
            "autostart": "true",
            "use_lifecycle_manager": "false",
            "slam_params_file": PathJoinSubstitution([".", "parameters", "slam_toolbox.yaml"]),
            "use_sim_time": sim_mode,
        }.items(),
    )
    start = OpaqueFunction(function=_start_publisher, condition=live)
    return LaunchDescription([start, rf2o_odom, slam_toolbox])


def start_pose(map_file: str) -> tuple[float, float]:
    """Read where Georg starts in the world.

    Args:
        map_file: Map YAML of the world; empty or missing = no world known.
    Returns:
        x, y of the start marker in metres, or the origin without a world or marker.
    """
    path = Path(map_file)
    if not map_file or not path.is_file():
        return (0.0, 0.0)
    objects = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("objects") or {}
    for entry in objects.values():
        if entry.get("type") == "sim_start":
            return (float(entry["position"][0]), float(entry["position"][1]))
    return (0.0, 0.0)


def _start_publisher(context: LaunchContext) -> list:
    map_file = LaunchConfiguration("map_file", default="").perform(context)
    x, y = start_pose(map_file)
    # rf2o reads the first message only; repeating covers a late start of rf2o
    pose = f"{{pose: {{pose: {{position: {{x: {x}, y: {y}}}, orientation: {{w: 1.0}}}}}}}}"
    return [
        LogInfo(msg=f"start pose {x:.2f} {y:.2f} (map {map_file or 'none'})"),
        ExecuteProcess(
            cmd=["ros2", "topic", "pub", "-r", "1", START_TOPIC, "nav_msgs/msg/Odometry", pose],
            output="log",
        ),
    ]
