# pkg_examples

Reference package: one topic example and one cancellable action example, built after `AGENTS.md`.

Owner: Lenny Kossyk · Status: tested in container

## Flow

```mermaid
flowchart LR
    A[/georg/examples/object_position/] --> N(grasp_hand_selector)
    N --> B[/georg/examples/grasp_hand/]
    C(countdown_client) -- goal / cancel --> S(countdown_server)
    S -- feedback / result --> C
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class CountdownClient {
    cancel_after_s
    start
    on_cancel_timer() None
    on_feedback(msg: Countdown.Impl.FeedbackMessage) None
    on_goal_response(future: Future) None
    on_result(future: Future) None
    on_start_timer() None
  }
  class CountdownServer {
    max_start
    period_s
    on_cancel(_goal_handle: ServerGoalHandle) CancelResponse
    on_execute(goal_handle: ServerGoalHandle) Countdown.Result
    on_goal(goal: Countdown.Goal) GoalResponse
  }
  class GraspChoice {
    distance_m : float
    hand
  }
  class GraspHandSelector {
    max_reach_m
    publisher
    on_object_position(msg: Point) None
  }
  class Hand {
    name
  }
  GraspChoice --> Hand : hand
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `/georg/examples/object_position` | `geometry_msgs/Point` | in | object position in the robot frame [m] |
| `/georg/examples/grasp_hand` | `std_msgs/String` | out | `left` / `right` |
| `/georg/examples/countdown` | `georg_examples_msgs/Countdown` | action | counts `start` down to 0, cancellable |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `grasp_hand_selector.max_reach_m` | float | 0.6 | reach of the arm [m] |
| `countdown_server.period_s` | float | 1.0 | time per countdown step [s] |
| `countdown_server.max_start` | int | 10 | largest accepted start value |
| `countdown_client.start` | int | 5 | first countdown value |
| `countdown_client.cancel_after_s` | float | 0.0 | cancel after this time [s]; 0 = never |

## Run

```bash
ROS_DOMAIN_ID=42 docker compose up --build
docker exec examples bash -ic "ros2 run examples countdown_client_node --ros-args -r __ns:=/georg/examples -p cancel_after_s:=2.5"
cd examples && pytest examples
```
