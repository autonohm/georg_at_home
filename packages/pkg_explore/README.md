# pkg_explore

Autonomous exploration on Nav2: two frontier explorers (built from source, pinned), compared in the sim.

Owner: Lenny Kossyk · Status: in progress (P9: comparison `frontier_exploration_ros2` vs `explore_lite`)

## Flow

```mermaid
flowchart LR
    M[/map, global_costmap/] --> E(explore_frontier or explore_lite)
    C[control_exploration] -->|start, stop| E
    E -->|NavigateToPose| N(nav2)
    E --> D[/exploration_complete, /explore/frontiers/]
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
| `/map` | `nav_msgs/OccupancyGrid` | in | SLAM map, frontiers are searched in it |
| `/global_costmap/costmap` | `nav_msgs/OccupancyGrid` | in | filters frontiers the robot cannot reach |
| `navigate_to_pose` | `nav2_msgs/NavigateToPose` | out | next frontier as goal |
| `/control_exploration` | `frontier_exploration_ros2/ControlExploration` | in | start (1) / stop (2), frontier explorer only |
| `/exploration_complete` | `std_msgs/Empty` | out | nothing left to explore, frontier explorer only |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `config/frontier.yaml` | YAML | `autostart: false` | overrides of the frontier explorer's own `params.yaml` |
| `config/explore_lite.yaml` | YAML | `planner_frequency: 0.5` | overrides of `explore_lite`'s own `params.yaml` (starts at once) |

## Run

```bash
packages/pkg_explore/validate/check_explore.bash results/<date>/p9_explore_frontier frontier   # sim, ~15 min
docker compose -p georg -f packages/pkg_explore/docker-compose.yaml --profile explore_frontier up explore_frontier
```
