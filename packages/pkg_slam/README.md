# pkg_slam

Combines two lidar scans to estimate motion and build the map used by [Nav2](../pkg_nav2/README.md).

Owner: Unassigned · Status: sim / robot / replay

## Flow

```mermaid
flowchart LR
    lidar[Robot or simulator] -->|lidar1/scan, lidar2/scan| merge[laser_scan_merger]
    merge -->|merged_scan| rf[rf2o]
    merge -->|merged_scan| slam[slam_toolbox]
    rf -->|odom to base_footprint| slam
    rf -->|odom/lidar| nav[Nav2]
    slam -->|map, map to odom| nav
```

## Classes

- [sick_scan_xd 3.8.0](https://github.com/SICKAG/sick_scan_xd/tree/3.8.0) drives the TIM571 lidars on the robot.
- [laser_scan_merger](https://github.com/BruceChanJianLe/laser_scan_merger) combines scans in `base_link`.
- [rf2o](https://github.com/MAPIRlab/rf2o_laser_odometry) estimates motion. [Replay](../pkg_replay/README.md) supplies recorded odometry instead.
- [slam_toolbox](https://github.com/SteveMacenski/slam_toolbox) builds the occupancy grid.

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `lidar1/scan`, `lidar2/scan` | `sensor_msgs/LaserScan` | in | One scan per lidar |
| `merged_scan` | `sensor_msgs/LaserScan` | out | Combined scan |
| `odom/lidar` | `nav_msgs/Odometry` | out | Lidar odometry without wheel or IMU fusion |
| `map` | `nav_msgs/OccupancyGrid` | out | Occupied, free and unknown cells |
| `tf` | `tf2_msgs/TFMessage` | out | `map → odom → base_footprint` |

## Parameters

| [Parameters](config/parameters/) | Default | Meaning |
|---|---|---|
| `freq` | 14.5 Hz | rf2o update rate |
| `resolution` | 0.05 m | Map cell size |
| `map_update_interval` | 5 s | Map refresh interval |

[World files](maps/) mount read-only at `/maps`. [Launch](config/slam.launch.py) reads `sim_start` for the initial position, falling back to (0, 0).

## Run

- Start `./projectctl.bash up sim` and select [Lichtblick → nav](../pkg_viz/README.md#run).
- RViz alternative in a connected ROS shell from the repo root · `rviz2 -d packages/pkg_viz/georg_slam.rviz`
- For noisy map edges, compare each raw scan with `merged_scan` before tuning SLAM.
