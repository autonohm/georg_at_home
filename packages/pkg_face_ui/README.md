# pkg_face_ui

Displays Georg’s eyes, yes/no prompts and a touch keyboard on the robot.

Owner: Unassigned · Status: robot

## Flow

```mermaid
flowchart LR
    gaze[Face tracker] -->|face_center| eyes[pib_ui_rs]
    client[ROS client] -->|face/emotion| eyes
    client -->|face/confirm, face/ask_text| eyes
    eyes -->|answer or text| client
```

## Classes

[pib_ui_rs](georg_face/README.md) · Rust with Bevy for rendering and [r2r](georg_face/src/ros2.rs) for ROS 2.

<!-- diagram:start -->
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `/face/emotion` | `std_msgs/String` | in | `idle`, `happy`, `sleepy`, `surprised` |
| `/face_center` | `std_msgs/Float32MultiArray` | in | Camera XYZ in mm, all zeros = no face |
| `/face/confirm` | `pib_face_interfaces/Confirm` | action | 0 no, 1 yes, 2 timeout |
| `/face/ask_text` | `pib_face_interfaces/AskText` | action | Return typed text |

One dialog at a time. The app rejects additional goals.

## Parameters

| [config.yaml](config/config.yaml) | Controls |
|---|---|
| `camera` | Axis flips, offset and gaze sensitivity |
| `eyes` | Range, speed and tracking timeout |
| `blink` | Blink length and pauses |
| `idle` | Drift when no face is visible |

All values are required. On a restart loop, check `docker logs face_ui` for missing or misspelled keys.

## Run

- Code changes · `./projectctl.bash build real face_ui`, then recreate the service in the real profile.
- Config changes · `docker restart face_ui` reloads the mounted file.
- Host X11 · `DISPLAY`, `/tmp/.X11-unix` and `XAUTHORITY`. `F11` toggles fullscreen. `Esc` exits and Docker restarts the app.
- [Local build, Windows controls and ROS examples](georg_face/README.md)
