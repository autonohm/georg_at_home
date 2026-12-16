# drive

Drives Georg's wheels: joystick and Nav2 → `twist_mux` → `twist_limiter` → EduArt motor driver.
Uses [edu_robot](https://github.com/EduArt-Robotik/edu_robot) and
[edu_robot_control](https://github.com/EduArt-Robotik/edu_robot_control) (EduArt, pinned in the
`Dockerfile`), `joy_linux` and `twist_mux`.

Owner: Lenny Kossyk · Status: robot; sim runs everything except the motor driver

## Flow

```mermaid
flowchart LR
    J[/joystick/] --> RC(remote_control)
    RC -->|cmd_vel/teleop_raw| U(joy_idle_filter)
    U -->|cmd_vel/teleop, priority 100| M(twist_mux)
    N[/cmd_vel/nav/] -->|priority 10| M
    L[/vel_locks/task_manager/] -->|lock, priority 50| M
    S[/safety/velocity_lock/] -->|lock, priority 50| M
    M -->|cmd_vel/limiter| T(twist_limiter)
    T --> C[/cmd_vel/]
    C --> D(edu_robot)
    D --> O[/odom/wheel/]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class TwistLimiter {
    last_input
    max_steps : tuple
    maximums : tuple
    output : tuple
    publisher
    target : tuple
    timeout_s
    on_command(msg: Twist) None
    on_tick() None
  }
  class JoyIdleFilter {
    last : tuple
    publisher
    on_command(msg: Twist) None
  }
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `cmd_vel/nav` | `geometry_msgs/Twist` | in | Nav2, priority 10 |
| `vel_locks/task_manager` | `std_msgs/Bool` | in | heartbeat of the task manager; silent 0.5 s → Nav2 blocked |
| `safety/velocity_lock` | `std_msgs/Bool` | in | pkg_safety; locked or silent 0.5 s → Nav2 blocked |
| `cmd_vel/teleop_raw` | `geometry_msgs/Twist` | in | joystick via `remote_control` |
| `/cmd_vel` | `geometry_msgs/Twist` | out | limited velocity, 20 Hz; zeros for `hold_zeros_s` after the last motion, then silent |
| `odom/wheel` | `nav_msgs/Odometry` | out | wheel odometry (robot only) |
| `set_mode` | `edu_robot/SetMode` | client | `twist_limiter` enables the motors when motion resumes; the driver disables them after 1 s without a Twist (robot only) |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `maximum.linear.x`, `.y` | float | 0.47 | top speed [m/s] |
| `maximum.angular.z` | float | 1.55 | top turn rate [rad/s] |
| `acceleration_limit_linear` | float | 0.2 | [m/s²] |
| `acceleration_limit_angular` | float | 0.2 | [rad/s²] |
| `publisher_hz` | float | 20.0 | output rate [Hz] |
| `hold_zeros_s` | float | 10.0 | zeros after the last motion, then silent [s] |
| `input_timeout_s` | float | 0.3 | no input this long → brake to zero [s] |
| `topics`, `locks` | – | `twist_mux` in `params.yaml` | sources and locks with priority and timeout |
| `joy_mapping` | – | `config/edu_robot_controller.yaml` | buttons and axes of the Logitech controller |

## Run

```bash
./projectctl.bash up sim    # everything except the motor driver
pytest packages/pkg_drive/drive/drive
./projectctl.bash up real   # with edu_robot and the joystick – robot only
```
