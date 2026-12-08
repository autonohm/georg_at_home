"""Launch slam_toolbox and, on the robot, rf2o laser odometry (run from this folder)."""

from launch.actions import IncludeLaunchDescription
from launch.conditions import UnlessCondition
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    """Start rf2o (not in sim_mode) and slam_toolbox in mapping mode.

    Returns:
        rf2o node and slam_toolbox include, both honouring sim_mode as use_sim_time.
    """
    sim_mode = LaunchConfiguration("sim_mode")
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
        # in sim the simulator publishes odom -> base_footprint itself
        condition=UnlessCondition(sim_mode),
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
    return LaunchDescription([rf2o_odom, slam_toolbox])
