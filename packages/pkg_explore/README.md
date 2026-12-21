# pkg_explore

Sends Nav2 to frontiers where mapped free space meets unknown space.

Owner: Lenny Kossyk · Status: sim comparison in progress

- [Frontier explorer](config/frontier.yaml) waits for a start command. [explore_lite](config/explore_lite.yaml) starts immediately.
- Both versions are pinned in the [Dockerfile](Dockerfile). Compare coverage in the same simulated arena.

## Flow

```mermaid
flowchart LR
    M[/map, global_costmap/] --> E(explore_frontier or explore_lite)
    C[control_exploration] -->|start, stop| E
    E -->|NavigateToPose| N(nav2)
    E --> D[/exploration_complete, /explore/frontiers/]
```

## Classes

Two external ROS packages · [build and versions](Dockerfile)

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `/map` | `nav_msgs/OccupancyGrid` | in | SLAM map, frontiers are searched in it |
| `/global_costmap/costmap` | `nav_msgs/OccupancyGrid` | in | filters frontiers the robot cannot reach |
| `navigate_to_pose` | `nav2_msgs/NavigateToPose` | client | next frontier as goal |
| `/control_exploration` | `frontier_exploration_ros2/ControlExploration` | in | start (1) / stop (2), frontier explorer only |
| `/exploration_complete` | `std_msgs/Empty` | out | nothing left to explore, frontier explorer only |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `config/frontier.yaml` | YAML | `autostart: false` | overrides of the frontier explorer's own `params.yaml` |
| `config/explore_lite.yaml` | YAML | `planner_frequency: 0.5` | overrides of `explore_lite`'s own `params.yaml` (starts at once) |

## Run

Choose a comparison run (`frontier` or `lite`, fresh output directory) or launch the standalone explorer on the default sim domain.

```bash
packages/pkg_explore/validate/check_explore.bash results/$(date +%F)/p9_explore_frontier frontier   # sim, ~15 min
ROS_DOMAIN_ID=30 GEORG_SIM_MODE=true docker compose -p georg -f packages/pkg_explore/docker-compose.yaml --profile explore_frontier up explore_frontier
```
