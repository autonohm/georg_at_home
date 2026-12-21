# pib_ui_rs

Runs the [Georg face display](../README.md) locally with ROS 2 on Linux or keyboard controls on Windows.

## Linux build

Ubuntu 24.04 · ROS 2 Jazzy · Rust · run in `packages/pkg_face_ui/georg_face`.

```bash
sudo apt install ros-dev-tools clang libclang-dev build-essential
source /opt/ros/jazzy/setup.bash
colcon build --packages-select pib_face_interfaces
source install/setup.bash
FACE_CONFIG=../config/config.yaml cargo run --release
```

- Build the [action definitions](pib_face_interfaces/action/) first so `r2r` can generate Rust bindings.
- Source both setup files in every ROS terminal. `F11` toggles fullscreen, `Esc` closes the face.

## ROS examples

```bash
ros2 topic pub --once /face/emotion std_msgs/msg/String "data: 'happy'"
ros2 topic pub -r 10 /face_center std_msgs/msg/Float32MultiArray "{data: [100.0, 0.0, 800.0]}"
ros2 action send_goal /face/confirm pib_face_interfaces/action/Confirm "{question: 'Grab that bottle?'}" --feedback
ros2 action send_goal /face/ask_text pib_face_interfaces/action/AskText "{title: 'Favourite drink?'}" --feedback
```

- Emotion aliases · `neutral` → `idle`, `tired` → `sleepy`. Unknown names fall back to idle.
- Gaze · camera XYZ in mm, all zeros for no face. Idle drift resumes after 2 s by default.
- Dialogs · `screen_visible` feedback, one active goal. Cancelling returns to the eyes.
- Confirm · yes (1), no (0), timeout after 30 s (2). Text · `success` and `text`, empty on cancel or 60 s timeout.

## Windows preview

Install [Rust](https://rustup.rs) and Visual Studio C++ Build Tools, then run in PowerShell without ROS.

```powershell
$env:FACE_CONFIG = "../config/config.yaml"
cargo run --release
```

- Mouse · gaze. `1`–`4` · emotions.
- `C` · confirm with `Y` or `N`. `H` · keyboard with `Enter` to submit or `Esc` to cancel.
