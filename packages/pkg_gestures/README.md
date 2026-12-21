# pkg_gestures

Gestures (point, greet, look at, hands) and face follow of pib as their own container; moved out of `pkg_task_manager`.

Owner: Lenny Kossyk (gesture code by earlier students, authors unknown) · Status: robot only (no motors in sim)

## Flow
Question: sollte das nicht wenedern auch per pkg_bridge laufen bzw. ist das pkg nicht generell durch cuRobo und IK unnötig ???
Question: zudem wieso ist safety da nicht irgendwo involviert zum blocken oder kp weiterleiten als gate wobei am besten safety immer ganz am ende interception sollte ?  
Question: generell verstehe den aufbau des packages nicht auch mit face follow das so ne frage auch gehört das hier her oder wo hin eigentlich maybe unter sonstiges wie doorbell oder so was richtung interactions und sowas würde posen dann auc passen ?  JA voralle warum pkg_face_follow und dann noch die ordner hier hä wieso ??? 

```mermaid
flowchart LR
    T(task_manager) -- pib_gestures_interface --> G(pib_gestures_server)
    G -- HTTP pib_sdk shim --> S(pib-sdk-service)
    S -- rosbridge --> P[/pib-backend/]
```

## Classes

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

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `pib_gestures_interface` | `georg_gesture_msgs/PibGesturesInterface` | action | gesture with side, mode, hand and target vector |
| `face_follow_interface` | `georg_gesture_msgs/PibFaceFollowInterface` | action | follow a face with the head |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `PIB_SDK_URL` | env | `http://pib-sdk-service:8000` | where the pib_sdk shim sends gesture calls |

## Run

```bash
./projectctl.bash up real   # gestures and pib-sdk-service; in sim only the server starts
```
