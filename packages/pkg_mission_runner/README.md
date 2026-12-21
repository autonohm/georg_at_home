# pkg_mission_runner

Runs mounted BehaviorTree.CPP XML missions; its blocks call Georg's ROS interfaces directly.

Owner: Lenny Kossyk · Status: unit-tested only, not in sim (direct blocks)

## Flow
question könnten wir das nicht als sub unter taskmanger und rai auch als sub unter taskmanager ? gnerell wie arbeitet rai im vergleich zu mission runner ? 
Question wird wo gut erklärt wie die xml aufgebaut sind und wie das alles fuktioniert und wie man welche startet  ? 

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

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `mission_runner/run_tree` | `btcpp_ros2_interfaces/ExecuteTree` | in | mission id, payload `{run_id, request_id}` |
| `task_manager/task_events` | `georg_task_manager_msgs/TaskEvent` | out | start and end of every block |
| `mission_runner/heartbeat` | `std_msgs/Empty` | out, 5 Hz | silent 0.5 s → pkg_safety stops the base |
| `speech/speak`, `audio/listen` | `georg_speech_msgs` actions | client | Speak, Listen |
| `pib_gestures_interface` | `georg_gesture_msgs/PibGesturesInterface` | client | Gesture |
| `navigate_to_pose`, `spin` | `nav2_msgs` actions | client | NavigateToPose, Spin (pkg_safety may cancel them) |
| `/start_model`, `/stop_model` | `datatypes` services | client | StartDetection, StopDetection |
| `perception/describe_scene` | `georg_perception_msgs/DescribeScene` | client | DescribeScene |
| `places/get_pose` | `georg_task_manager_msgs/GetPlacePose` | client | PlacePose (inside SubTree DriveTo) |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `missions_dir` | string | `/missions` | mission XML files, mounted from `config/missions/` |
| `palette_file` | string | `/georg_nodes.xml` | blocks and SubTrees, mounted from `config/georg_nodes.xml` |
| `tick_period_s` | float | 0.02 | tree tick period in ROS seconds |

## Run

```bash
./projectctl.bash build sim
./projectctl.bash up sim
```
