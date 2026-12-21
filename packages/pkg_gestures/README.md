# pkg_gestures

Runs two ROS action servers for scripted gestures and continuous head tracking.

Owner: Lenny Kossyk · Status: sim servers / robot SDK

- [Gestures](pib_gestures_action/README.md) use the robot’s SDK service via HTTP and rosbridge. **This path bypasses the motion gate.**
- [Face follow](pib_facefollow_action/README.md) sends head targets through the [gate](../pkg_safety/README.md).
- For named poses use [pib_bridge](../pkg_pib_bridge/README.md). For a palm target use [arm IK](../pkg_body_kinematics/README.md).

## Flow

```mermaid
flowchart LR
    T[Task manager or mission runner] -->|pib_gestures_interface| G[pib_gestures_server]
    G -- HTTP pib_sdk shim --> S(pib-sdk-service)
    S -->|rosbridge| P[pib-backend]
    A[Face follow client] -->|face_follow_interface| F[pib_facefollow_server]
    F -->|safety/apply_joint_trajectory| M[motion_gate]
```

## Classes

[Legacy gesture code](pib_gestures_action/modules/pib_gestures/README.md) by earlier students, authors unknown.

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class ActionTemplateClient {
    goal_msg
    create_goal(pib_gesture, vector_x, vector_y, vector_z, pib_side, pib_mode, pib_hand)
    feedback_callback(feedback_msg)
    get_result_callback(future)
    goal_response_callback(future)
    send_goal(goal)
  }
  class PibGesturesServer {
    gesture_functions : dict
    create_object_vector(vector)
    execute_callback(goal_handle)
    goal_callback(goal_handle)
    parameters_complete(goal_handle)
  }
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `pib_gestures_interface` | `georg_gesture_msgs/PibGesturesInterface` | action | gesture with side, mode, hand and target vector |
| `face_follow_interface` | `georg_gesture_msgs/PibFaceFollowInterface` | action | follow a face with the head |
| `face_follower/stop` | `std_srvs/Trigger` | service | Stop tracking |
| `safety/apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | client | Head targets |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `PIB_SDK_URL` | env | `http://pib-sdk-service:8000` | where the pib_sdk shim sends gesture calls |

## Run

```bash
./projectctl.bash up real   # gestures and pib-sdk-service; sim starts the action servers without the SDK service
```
