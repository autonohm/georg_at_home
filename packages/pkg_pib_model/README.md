# pkg_pib_model

Converts pib motor states to movable URDF joints and provides fake motors for simulation.

Owner: Lenny Kossyk · Status: in progress

## Flow

```mermaid
flowchart LR
    A["pib-backend or fake motors"] -->|joint_states| B(pib_model)
    B -->|pib/joint_states| C(robot_state_publisher)
    D["Georg robot_description"] --> B
    B -->|georg_full/robot_description| E(Lichtblick)
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class FakeMotors {
    feedback_pub
    max_step
    pose_library
    pose_server
    position : dict
    state_pub
    target : dict
  }
  class MotorMapping {
    by_joint
    driven
    joints
    motor_names : list[str]
    joint_names() list[str]
    joint_positions(motor_centideg: dict[str, float]) dict[str, float]
    joint_rad_to_motor_centideg(motor: str, rad: float) float
    motor_to_joint_rad(motor: str, centideg: float) float
  }
  class Mount {
    child : str
    parent : str
    rpy : tuple
    xyz : tuple
  }
  class PibModelNode {
    full_pub
    hide_mesh
    joint_pub
    mapping
    motors : dict
    mount
    pib_urdf
    static_tf
  }
  Mount --* PibModelNode : mount
  MotorMapping --* PibModelNode : mapping
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `joint_states` | `sensor_msgs/JointState` | in / sim out | Motor positions in centidegrees |
| `pib/joint_states` | `sensor_msgs/JointState` | out | URDF angles in radians |
| `robot_description` | `std_msgs/String` | in | Georg URDF |
| `georg_full/robot_description` | `std_msgs/String` | out | Combined URDF |
| `pib/pose` | `georg_gesture_msgs/PibPose` | sim action | Named pose or sequence |
| `apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | sim service | Motor targets in radians |
| `joint_trajectory` | `trajectory_msgs/JointTrajectory` | sim out | Per-motor feedback in radians |
| `fake_motors/command` | `trajectory_msgs/JointTrajectory` | sim in | Motor targets in radians |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `model_dir` | string | package share | Converted model directory |
| `mount_xyz`, `mount_rpy` | float arrays | see YAML | pib mount in metres and radians |
| `camera_xyz`, `camera_rpy` | float arrays | see YAML | Camera offset in metres and radians |
| `max_speed_deg_s` | float | 90.0 | Simulated motor speed in degrees per second |
| `poses_file` | string | package config | Named poses and sequences |
| `start_pose` | string | fahren | Pose the fake motors start in |

## Run

```bash
./projectctl.bash up sim
PYTHONPATH=packages/pkg_pib_model/pib_model pytest -q packages/pkg_pib_model/pib_model/pib_model/test_core.py
```
