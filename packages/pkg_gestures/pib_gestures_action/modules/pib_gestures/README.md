# pib_gestures

Converts gesture targets into joint commands for the pib SDK.

[ROS goals and CLI examples](../../README.md) · [License](LICENSE)

## Where to look

| File | Role |
|---|---|
| [config/gestures.py](src/pib_gestures/config/gestures.py) | Valid gestures, sides, hand shapes and modes |
| [geometry](src/pib_gestures/geometry/) | Target vectors |
| [core](src/pib_gestures/core/) | One implementation per gesture |
| [core/__init__.py](src/pib_gestures/core/__init__.py) | Functions available to the ROS server |
| [Server](../pib_gestures_server.py) | Goal validation, argument mapping and dispatch |

## Coordinates

- Use millimetres for targets. The origin lies between the shoulders, with x forward, y left and z up.
- [locate_object](src/pib_gestures/core/locate_object_core.py) starts in the head camera frame and accounts for head rotation.
- Geometry calculations use radians. Check the [gesture configuration](src/pib_gestures/config/gestures.py) for joint angles in degrees.

## Add a gesture

1. Implement the movement in `core/` and export it from `core/__init__.py`.
2. Register the name, modes and hand shapes in `config/gestures.py`.
3. Update `parameters_complete`, argument mapping and `gesture_functions` in the server.
4. Rebuild the package. Changes to the action fields also require rebuilding [the interfaces](../../../../pkg_interfaces/README.md) and their consumers.
