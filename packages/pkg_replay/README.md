# pkg_replay

Rebuilds a map from recorded sensors by running [SLAM](../pkg_slam/README.md) on the recording’s clock.

Owner: Lenny Kossyk · Status: recordings with `/merged_scan`

- To inspect the original map, open the MCAP in [Lichtblick](../pkg_viz/README.md#run). Replay filters out the old map and its transforms.

## Flow

```mermaid
flowchart LR
    B[/results/…/bag/] --> F(raw_only)
    F -->|without /map, map → odom| P(ros2 bag play --clock)
    P --> S[/merged_scan, /odom, /tf, /clock …/]
    S --> L(slam, profile replay)
    L --> M[/map, map → odom/]
```

## Classes

[raw_only](replay/replay/raw_only.py) filters the bag before playback.

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| recording below `results/` | rosbag2 MCAP | in | read only (`GEORG_REPLAY_BAG`) |
| `keep_topics` of the recording | as recorded | out | raw sensors and recorded decisions |
| `/clock` | `rosgraph_msgs/Clock` | out | time of the recording |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `raw_only.keep_topics` | list | scan, odom, tf, ground truth, decisions | topics copied from the recording |
| `raw_only.drop_frames` | list | `["map"]` | transforms from or to these frames are dropped |

## Run

Use a bag directory relative to `results/`. The second command runs just the filter in a temporary container.

```bash
GEORG_REPLAY_BAG=2026-12-10/p8_replay_source/bag ./projectctl.bash up replay
docker run --rm -v "$PWD/results:/results:ro" replay ros2 run replay raw_only /results/2026-12-10/p8_replay_source/bag /tmp/raw
pytest packages/pkg_replay/replay/replay
```
