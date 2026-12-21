# pkg_viz

Shows live ROS data in Lichtblick or RViz and replays MCAP recordings in the browser.

Owner: Unassigned · Status: sim / operator

## Flow

```mermaid
flowchart LR
    ROS[ROS 2] --> bridge[foxglove_bridge] -->|WebSocket| L[Lichtblick]
    file[MCAP file] --> L
    ROS --> RViz
    world[World splat] --> SuperSplat
```

## Classes

Existing tools only · [RViz launch](config/operator.launch.py) · [Layout importer](config/lichtblick_start/index.html)

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `ws://localhost:8765` | Foxglove WebSocket | in | Live ROS connection for Lichtblick |
| `*.mcap` | recording | in | Open a local file in Lichtblick to replay a run |
| `map` | `nav_msgs/OccupancyGrid` | in | Navigation view |
| `georg_full/robot_description` | `std_msgs/String` | in | Complete robot model |
| `oak/rgb/image_raw/compressed` | `sensor_msgs/CompressedImage` | in | Head camera |
| `cmd_vel/teleop_raw` | `geometry_msgs/Twist` | out | Joystick commands |

## Parameters

| Service | Port | Configuration |
|---|---|---|
| Lichtblick | 8080 | [Default view](config/lichtblick_layout.json) · [Task layouts](config/layouts/) |
| SuperSplat | 8082 | Local 3D scan of the selected world, independent of live ROS data |

## Run

1. From the repo root, run `./projectctl.bash up sim`.
2. Open [Lichtblick](http://localhost:8080/lichtblick_start/). Wait for the four layouts to import and the live connection to open.
3. Pick a layout from the layout menu.

| Layout | Start here |
|---|---|
| `nav` | Find Georg on the map and inspect the planned route |
| `sim` | View the head camera and switch worlds |
| `teleop` | Drive in simulation with the joystick |
| `agent` | Inspect chest detections with [`GEORG_PERCEPTION=camera`](../pkg_object_detection/README.md#run) |

No live data? Check `./projectctl.bash status` and `./projectctl.bash logs foxglove_bridge`.

<details>
<summary>RViz layout and light/dark theme</summary>

- In [Compose](docker-compose.yaml), temporarily drop `:ro` from `./config/:/root/config:ro` and recreate `viz`.
- Save in RViz. Discard unrelated window layout changes, restore `:ro` and recreate `viz`.
- In [qt5ct.conf](config/qt5ct/qt5ct.conf), switch `color_scheme_path` between `gruvbox-light.conf` and `gruvbox-dark.conf` in [colors](config/qt5ct/colors/).

</details>
