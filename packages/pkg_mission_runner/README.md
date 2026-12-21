# pkg_mission_runner

Executes BehaviorTree.CPP XML missions by calling ROS actions and services.

Owner: Lenny Kossyk · Status: unit-tested only, not in sim (direct blocks)

- [Task manager](../pkg_task_manager/README.md) selects the mission. The XML fixes the steps. In agent mode RAI chooses tools at runtime.
- Read [greeting.xml](mission_runner/config/missions/greeting.xml) top to bottom. `Sequence` runs steps in order, `SubTree` reuses [blocks](mission_runner/config/georg_nodes.xml), `{person}` passes a value.

## Flow

```mermaid
flowchart LR
    X[missions/*.xml + georg_nodes.xml] --> N(mission_runner)
    T[task_manager] -->|ExecuteTree| N
    N -->|Speak, Listen, Gesture| P[pib_bridge, gestures]
    N -->|NavigateToPose, Spin| V[Nav2]
    N -->|StartDetection, DescribeScene| D[object_detection]
    N -->|PlacePose| T
    N --> E[/task_manager/task_events/]
    N --> H[/mission_runner/heartbeat: pkg_safety/]
```

## Classes

[C++ blocks](mission_runner/src/) · [XML palette](mission_runner/config/georg_nodes.xml)

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `mission_runner/run_tree` | `btcpp_ros2_interfaces/ExecuteTree` | action | mission id, payload `{run_id, request_id}` |
| `task_manager/task_events` | `georg_task_manager_msgs/TaskEvent` | out | start and end of every block |
| `mission_runner/heartbeat` | `std_msgs/Empty` | out, 5 Hz | silent 0.5 s → pkg_safety blocks Nav2 |
| `speech/speak`, `audio/listen` | `georg_speech_msgs` actions | client | Speak, Listen |
| `pib_gestures_interface` | `georg_gesture_msgs/PibGesturesInterface` | client | Gesture |
| `navigate_to_pose`, `spin` | `nav2_msgs` actions | client | NavigateToPose, Spin (pkg_safety may cancel them) |
| `/start_model`, `/stop_model` | `datatypes` services | client | StartDetection, StopDetection |
| `perception/describe_scene` | `georg_perception_msgs/DescribeScene` | client | DescribeScene |
| `places/get_pose` | `georg_task_manager_msgs/GetPlacePose` | client | PlacePose (inside SubTree DriveTo) |

## Parameters

| [params.yaml](mission_runner/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `missions_dir` | string | `/missions` | mission XML files, mounted from [missions](mission_runner/config/missions/) |
| `palette_file` | string | `/georg_nodes.xml` | blocks and SubTrees, mounted from `config/georg_nodes.xml` |
| `tick_period_s` | float | 0.02 | tree tick period in ROS seconds |

## Run

After startup, [request `greeting` through the task manager](../pkg_task_manager/README.md#run). Follow `task_manager/task_events` for individual steps.

```bash
./projectctl.bash build sim
./projectctl.bash up sim
```
