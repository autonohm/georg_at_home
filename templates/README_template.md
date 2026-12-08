# <name>

Chooses the hand Georg uses to grasp an object. *(one sentence)*

Owner: <name> · Status: <sim / robot / in progress>

## Flow

```mermaid
flowchart LR
    A[/georg/examples/object_position/] --> N(grasp_hand_selector)
    N --> B[/georg/examples/grasp_hand/]
```

## Classes

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `/georg/examples/object_position` | `geometry_msgs/Point` | in | object position [m] |
| `/georg/examples/grasp_hand` | `std_msgs/String` | out | `left` / `right` |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `max_reach_m` | float | 0.6 | reach of the arm [m] |

## Run

```bash
colcon build --packages-select <name> && source install/setup.bash
ros2 launch <name> <name>.launch.py
pytest <name>/test
```
