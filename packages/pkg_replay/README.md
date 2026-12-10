# pkg_replay

Replays a recording without its SLAM output, so the live stack (SLAM) runs on it like on the robot.

Owner: Lenny Kossyk · Status: sim recordings (gate recordings with `/merged_scan`)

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

<!-- diagram:start -->
```mermaid
classDiagram
```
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

```bash
GEORG_REPLAY_BAG=2026-12-10/p8_replay_source/bag ./projectctl.bash up replay
docker run --rm -v $PWD/results:/results:ro replay ros2 run replay raw_only /results/<run>/bag /tmp/raw
cd replay && pytest replay
```
