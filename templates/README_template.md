# pkg_<name>

Chooses the hand Georg uses to grasp an object.

Owner: <name> · Status: <sim / robot / in progress>

## Flow

```mermaid
flowchart LR
    A[/examples/object_position/] --> N(grasp_hand_selector)
    N --> B[/examples/grasp_hand/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `examples/object_position` | `geometry_msgs/Point` | in | object position [m] |
| `examples/grasp_hand` | `std_msgs/String` | out | `left` / `right` |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `max_reach_m` | float | 0.6 | reach of the arm [m] |

## Run

<!-- From the repo root. Keep only applicable commands, at most three. -->

```bash
./projectctl.bash up sim
./projectctl.bash logs <name>
pytest packages/pkg_<name>/<name>/<name>
```
