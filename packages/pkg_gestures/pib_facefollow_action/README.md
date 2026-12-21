# pib_facefollow_action

Turns pib’s head towards a face until the client cancels or stops tracking.

[Both gesture servers](../README.md) · [Action definition](../../pkg_interfaces/georg_gesture_msgs/action/PibFaceFollowInterface.action) · [License](LICENSE)

## Flow

```mermaid
flowchart LR
    client[Client] -->|face_follow_interface| server[FaceFollowActionServer]
    server -->|enable tracking| follow[FaceFollower]
    camera[Face detector] -->|YuNet or face_center| follow
    joints[joint_states] --> follow
    follow -->|safety/apply_joint_trajectory| gate[motion_gate]
```

- [Server](modules/pib_facefollow_server.py) accepts one goal at a time.
- [Controller](modules/face_follow.py) converts face offsets to head angles and uses current motor positions.
- YuNet takes priority while fresh. The fallback reads `/face_center` as pixel offsets. [Face UI](../../pkg_face_ui/README.md) expects XYZ in mm on that topic.

## Goal

| Field | Behaviour |
|---|---|
| `use_yunet` | Request `face_detection_yunet_160x120` from the camera |
| `no_tilt` | Restrict tracking to horizontal turns |
| `gain` | Fraction of the angular error per update, defaults to 0.6 for non-positive values |
| `return_home` | Declared in the action, currently unused by the server |

## Start and stop

- [Launch](../config/gestures.launch.py) starts both servers idle. The [example client](modules/pib_facefollow_client.py) requests YuNet and gain 0.3.
- Cancel the action or call `ros2 service call /face_follower/stop std_srvs/srv/Trigger`.
- Check the action state and message. Cancellation and a stop request both return code `1`, errors return `-1`.
