# pkg_safety

L4 safety: every motion of the brain is confirmed here before it starts, and every decision is logged.

Owner: Lenny Kossyk · Status: sim (auto approval), robot refuses every motion until an operator confirmation exists

## Flow

```mermaid
flowchart LR
    B[brain: task manager] -->|safety/confirm_motion| N(motion_gate)
    N --> D[/safety/motion_decisions/]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class Decision {
    approved : bool
    reason : str
  }
  class MotionGate {
    allowed_frames : tuple
    auto_approve
    decisions
    on_confirm_motion(request: ConfirmMotion.Request, response: ConfirmMotion.Response) ConfirmMotion.Response
  }
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `safety/confirm_motion` | `georg_safety_msgs/ConfirmMotion` | service | requester, description, goal pose → approved, reason |
| `safety/motion_decisions` | `georg_safety_msgs/MotionDecision` | out | every decision with time stamp |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `auto_approve` | bool | false | approve every valid request; `true` only in profile `sim` (`GEORG_SIM_MODE`) |
| `allowed_frames` | list | `["map"]` | frames a goal pose may use |

## Run

```bash
./projectctl.bash up sim   # starts motion_gate with auto_approve:=true
cd safety && pytest safety
```
