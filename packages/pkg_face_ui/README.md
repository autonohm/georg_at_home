# face_ui

Face display for Georg: draws the pib eyes and shows simple on-screen dialogs.

Runs `pib_ui_rs` (Rust, Bevy + r2r) from [georg_face/](./georg_face/).
See its [README](./georg_face/README.md) for full interface details.

Question: wo das diagramm und alles wie es bei jedem package verpflichtend ist ?

## ROS interface

| Name             | Type                                        | Purpose                                              |
|------------------|---------------------------------------------|------------------------------------------------------|
| `/face/emotion`  | topic `std_msgs/String`                     | `idle`, `happy`, `sleepy`, `surprised`               |
| `/face_center`   | topic `std_msgs/Float32MultiArray`          | Face position `[x, y, z]` in mm (camera frame), `[0, 0, 0]` = no face |
| `/face/confirm`  | action `pib_face_interfaces/action/Confirm` | Yes/No question (`0` no, `1` yes, `2` timeout)       |
| `/face/ask_text` | action `pib_face_interfaces/action/AskText` | On-screen keyboard, returns the typed `text`         |

Only one dialog can be open at a time; further goals are rejected.

```bash
ros2 topic pub --once /face/emotion std_msgs/msg/String "data: 'happy'"
ros2 action send_goal /face/confirm pib_face_interfaces/action/Confirm "{question: 'Grab that bottle?'}"
```

## Build & run

```bash
./projectctl.bash build
./projectctl.bash up
```

The source code lives in [georg_face/](./georg_face/). Changes there are picked up by the next build.

## Config

All tunable values are in [config/config.yaml](./config/config.yaml), each with a short comment:

| Section  | What it sets                                                         |
|----------|----------------------------------------------------------------------|
| `camera` | Face position (mm) → eye direction: axis flips, camera offset, sensitivity |
| `eyes`   | How far and how fast the eyes move, timeout after the face is lost   |
| `blink`  | Blink length and pause between blinks                                |
| `idle`   | Drift of the eyes when no face is seen                               |

The folder is mounted into the container (`/config`), so a change only needs a restart, no rebuild:

```bash
docker restart georg-face_ui-1
docker logs georg-face_ui-1 | grep config   # "config: loaded /config/config.yaml"
```

Every value is required. If the file is missing or a value is missing or misspelled, the app
exits and the log names the problem (the container then keeps restarting until it is fixed).
For a local `cargo run` without Docker, pass the file: `FACE_CONFIG=../config/config.yaml`.

## Display

The window is drawn on the host's X server (`DISPLAY`, `/tmp/.X11-unix` and `$XAUTHORITY` are passed through).

`F11` toggles fullscreen, `Esc` closes the app (the container restarts it).
