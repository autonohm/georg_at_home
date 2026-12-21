# pib_gestures_action

Validates a gesture goal and calls the matching [pib_gestures function](modules/pib_gestures/README.md).

[Package overview](../README.md) · [Action fields](../../pkg_interfaces/georg_gesture_msgs/action/PibGesturesInterface.action) · [License](LICENSE)

**Robot motion** · The SDK path bypasses `motion_gate`. The sim starts the ROS server without the SDK service.

## Goal reference

| `pib_gesture` | Required inputs | `pib_mode` |
|---|---|---|
| `look_at` | Target | `none` |
| `point_to` | Target, side, `pib_hand` (`index_finger` or `open_hand`) | `straight_arm` or `bent_arm` |
| `greet_person` | Target, side | `wave` or `shake_hands` |
| `offer_hand` | Side | `horizontal_hand` or `vertical_hand` |
| `open_hand`, `close_hand` | Side | `none` |
| `locate_object` | Camera vector | `none` |
| `go_rest` | Mode | `arms_down` or `arms_zero` |

- `pib_side` · `left` or `right`. Use the literal `none` for unused side, mode and hand fields.
- `input_vector` · millimetres, `has_input_vector=true`. Targets are relative to the midpoint between the shoulders. `locate_object` uses the head camera.
- [Continuous face following](../pib_facefollow_action/README.md) has its own action server.

## Inspect the action

```bash
ros2 action info /pib_gestures_interface
ros2 interface show georg_gesture_msgs/action/PibGesturesInterface
ros2 run pib_gestures_action pib_gestures_client.py --help
```

<details>
<summary>Client arguments and troubleshooting</summary>

- [Client](modules/pib_gestures_client.py) example arguments · `point_to --x 1000 --y -200 --z -200 --pib_side left --pib_mode bent_arm --pib_hand open_hand`
- [Server](modules/pib_gestures_server.py) rejects missing inputs, unsupported combinations and concurrent goals.
- Result `success` · `0` executed, `1` outside joint limits, `2` cancelled, `-1` execution error. Read `message` for the reason.
- `locate_object` currently returns a vector from the core, but the server assigns it to the integer `success` field. The action does not populate `result_vector`.
- Executable missing? Check the installed `.py` name in [CMakeLists.txt](CMakeLists.txt), rebuild and source the workspace.

</details>
