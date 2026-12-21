# pkg_safety

Motion gate: base and arms move only while the operator holds enable; refusals are reported.

Owner: Lenny Kossyk · Status: sim (auto approval), robot: enable device still open

## Flow
question: velocity_lock guter name oder wäre ein andere besser ? 
question bei arm movement safety passend ? weil wie oder was prüft es ?

```mermaid
flowchart LR
    E[/safety/operator_enable/] --> N(motion_gate)
    V[/cmd_vel/nav/] --> N
    H[/task_manager/heartbeat, mission_runner/heartbeat/] --> N
    A[arm clients] -->|safety/apply_joint_trajectory| N
    N -->|allowed| J[pib-backend /apply_joint_trajectory]
    N --> L[/safety/velocity_lock/] --> T[twist_mux]
    N -->|cancel on refusal| G[Nav2 navigate_to_pose, spin]
    N --> D[/safety/motion_decisions/]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class Decision {
    allowed : bool
    reason : str
  }
  class MotionGate {
    auto_approve
    base_refused : bool
    cancel_clients
    decisions
    enable_timeout_s
    heartbeat_timeout_s
    last_beats_s : dict[str, float | None]
    last_enable_s : NoneType, float | None
    lock
    motors
    on_apply_joint_trajectory(request: ApplyJointTrajectory.Request, response: ApplyJointTrajectory.Response) ApplyJointTrajectory.Response
    on_heartbeat(topic: str) None
    on_lock_timer() None
    on_nav_command(msg: Twist) None
    on_operator_enable(msg: Bool) None
  }
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `safety/operator_enable` | `std_msgs/Bool` | in | true while the operator holds enable |
| `cmd_vel/nav` | `geometry_msgs/Twist` | in | Nav2 wants to move while locked → cancel its goals |
| `task_manager/heartbeat`, `mission_runner/heartbeat` | `std_msgs/Empty` | in | base locked while one is silent |
| `safety/apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | service | forwarded to `/apply_joint_trajectory` only if allowed |
| `apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | client | pib-backend motors (sim: pkg_pib_model) |
| `safety/velocity_lock` | `std_msgs/Bool` | out | twist_mux lock (priority 50), true = base locked |
| `safety/motion_decisions` | `georg_safety_msgs/MotionDecision` | out | every refusal with requester and reason |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `auto_approve` | bool | false | allow every motion; `true` only in profile `sim` (`GEORG_SIM_MODE`) |
| `enable_timeout_s` | float | 0.5 | enable counts this long after its last true [s] |
| `nav2_actions` | list | `["navigate_to_pose", "spin"]` | Nav2 actions cancelled on a refusal |
| `heartbeats` | list | task manager, mission runner | the base moves only while all of them beat |
| `heartbeat_timeout_s` | float | 0.5 | one heartbeat holds this long [s] |

## Run

```bash
./projectctl.bash up sim   # starts motion_gate with auto_approve:=true
cd safety && pytest safety
```
