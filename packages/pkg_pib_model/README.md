# pkg_pib_model

Publishes Georg's whole model: the base from [georg_description](https://github.com/autonohm/georg_description)
(Sam, pinned in the `Dockerfile`) and the movable pib on it, plus fake motors for simulation.

Owner: Lenny Kossyk · Status: in progress

Question: klar mahen das george_description ein repo ist und generell sollten wir aufdauer unser gesamtes modell eben das descrition ersetzen 
Question: warum dieser name georg_full/robot_description können wir da nen besseren finden
Question: was ist das pib/robot_state_pu und was ist pib frames explain.
## Flow

```mermaid
flowchart LR
    D(georg_description: robot_state_publisher) -->|robot_description| B(pib_model)
    D -->|base frames| T[/tf/]
    A["pib-backend or fake motors"] -->|joint_states| B
    B -->|pib/joint_states| C(pib/robot_state_publisher) -->|pib frames| T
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
| `robot_description` | `std_msgs/String` | out | Georg base URDF (georg_description) |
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
