# pkg_nav2

Plans a route to a goal and sends velocity commands to [drive](../pkg_drive/README.md).

Owner: Unassigned · Status: sim / robot

## Flow

```mermaid
flowchart LR
    goal[Navigation client] -->|navigate_to_pose| nav[Nav2]
    slam[SLAM] -->|map, merged_scan, odom/lidar| nav
    mem[Object memory] -->|perception/objects_cloud| nav
    nav -->|cmd_vel/nav| drive[twist_mux]
    nav -->|global_costmap/costmap| explore[Exploration]
```

## Classes

- [Bringup](docker-compose.yaml) waits for `/odom/lidar` from [SLAM](../pkg_slam/README.md) before starting Nav2.
- NavFn plans the route → MPPI tracks it → collision monitor filters velocity commands.

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `navigate_to_pose` | `nav2_msgs/NavigateToPose` | action | Drive to a pose |
| `spin` | `nav2_msgs/Spin` | action | Turn in place |
| `map` | `nav_msgs/OccupancyGrid` | in | Static layer |
| `merged_scan` | `sensor_msgs/LaserScan` | in | Obstacles |
| `odom/lidar` | `nav_msgs/Odometry` | in | Current velocity |
| `perception/objects_cloud` | `sensor_msgs/PointCloud2` | in | Remembered obstacles in the global costmap |
| `local_costmap/footprint`, `global_costmap/footprint` | `geometry_msgs/Polygon` | in | Updated robot outline |
| `global_costmap/costmap` | `nav_msgs/OccupancyGrid` | out | Traversal costs |
| `cmd_vel/nav` | `geometry_msgs/Twist` | out | Navigation velocity before arbitration |

## Parameters

| [nav2_params.yaml](config/parameters/nav2_params.yaml) | Default | Meaning |
|---|---|---|
| `controller_frequency` | 20 Hz | Path tracking |
| `footprint` | 0.60 × 0.70 m | Initial rectangle, including arms |
| `odom_topic` | `/odom/lidar` | Lidar odometry |

## Run

1. Start `./projectctl.bash up sim` and open [Lichtblick → nav](../pkg_viz/README.md#run).
2. If startup stalls, check `./projectctl.bash logs nav2` for the odometry wait.
3. If a goal has a route but the base stays still, check [velocity locks](../pkg_safety/README.md).
