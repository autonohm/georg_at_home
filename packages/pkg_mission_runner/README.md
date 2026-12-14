# pkg_mission_runner

Runs mounted BehaviorTree.CPP XML missions and delegates their leaves to the task manager.

Owner: Lenny Kossyk · Status: simulation

## Flow

```mermaid
flowchart LR
    X[Mounted XML] --> N(mission_runner)
    T[task_manager] -->|ExecuteTree| N
    N -->|RunTask| T
```

## Classes

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `mission_runner/run_tree` | `btcpp_ros2_interfaces/ExecuteTree` | in | Mission ID, run ID |
| `task_manager/run_task` | `georg_task_manager_msgs/RunTask` | out | Typed task goal |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `missions_dir` | string | `/missions` | Mounted mission XML files |
| `tick_period_s` | float | 0.02 | Tree tick period in ROS seconds |
| `task_server_timeout_s` | float | 0.5 | Leaf goal and cancellation response timeout |

## Run

```bash
./projectctl.bash build sim
./projectctl.bash up sim
```
