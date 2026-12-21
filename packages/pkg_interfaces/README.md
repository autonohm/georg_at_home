# pkg_interfaces

Defines the ROS messages, services and actions shared by Georg’s packages.

Owner: Lenny Kossyk · Status: sim / robot

## Flow

```mermaid
flowchart LR
    definitions[.msg, .srv, .action] --> build[rosidl] --> base[georg-ros:jazzy]
    base --> clients[Clients]
    base --> servers[Servers]
```

## Classes

ROS generates the types during the [base image build](../docker_base_image/Dockerfile). No standalone container (`PKG_IGNORE`).

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| ROS package | Content | Used by |
|---|---|---|
| [`georg_arm_msgs`](georg_arm_msgs/) | `Reach.msg`, `CheckReach.srv`, `MoveArm.action` | `pkg_body_kinematics` |
| [`georg_examples_msgs`](georg_examples_msgs/) | `Countdown.action` | `pkg_examples` |
| [`georg_gesture_msgs`](georg_gesture_msgs/) | `PibGesturesInterface`, `PibFaceFollowInterface`, `PibPose` actions | `pkg_gestures`, `pkg_pib_bridge`, `pkg_task_manager`, `pkg_mission_runner` |
| [`georg_safety_msgs`](georg_safety_msgs/) | `MotionDecision.msg` | `pkg_safety`, `pkg_task_manager` |
| [`georg_perception_msgs`](georg_perception_msgs/) | `Detect.srv`, `ListObjects.srv`, `DescribeScene.srv`, `LocateObject.action` | `pkg_sim`, `pkg_object_memory`, `pkg_object_detection`, `pkg_task_manager`, `pkg_mission_runner` |
| [`georg_sim_msgs`](georg_sim_msgs/) | `ResetSim.action`, `SetObject.srv` | `pkg_sim` |
| [`georg_speech_msgs`](georg_speech_msgs/) | `Speak`, `Listen` actions | `pkg_pib_bridge`, `pkg_task_manager`, `pkg_mission_runner` |
| [`georg_task_manager_msgs`](georg_task_manager_msgs/) | `StartMission`, `CancelMission`, `ListMissions`, `SetMode`, `Instruct`, `GetPlacePose` services, `MissionStatus`, `TaskEvent` | `pkg_task_manager`, `pkg_mission_runner` |

## Parameters

No runtime parameters. Each package lists its definitions in `CMakeLists.txt`.

## Run

- Inspect a type in a sourced ROS shell · `ros2 interface show georg_task_manager_msgs/srv/StartMission`
- After a change, run `./projectctl.bash build_base_image` and rebuild the consumers.
