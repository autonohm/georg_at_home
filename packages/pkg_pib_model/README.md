# pkg_pib_model

Combines Georg’s base and pib into one robot model for simulation and Lichtblick.

Owner: Lenny Kossyk · Status: in progress

- `robot_description` comes from the external [georg_description](https://github.com/autonohm/georg_description) repo, pinned in the [Dockerfile](Dockerfile).
- `georg_full/robot_description` adds pib. A second `robot_state_publisher` under `pib/` publishes transforms for moving links such as the arms and head.

## Flow

```mermaid
flowchart LR
    D(georg_description: robot_state_publisher) -->|robot_description| B(pib_model)
    D -->|base frames| T[/tf/]
    A["pib-backend, fake motors or MuJoCo"] -->|joint_states| B
    B -->|pib/joint_states| C(pib/robot_state_publisher) -->|pib frames| T
    B -->|georg_full/robot_description| E(Lichtblick)
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class Box {
    size : tuple
    xyz : tuple
  }
  class FakeMotors {
    feedback_pub
    max_step
    pose_library
    position : dict
    state_pub
    target : dict
    targets
  }
  class MotorMapping {
    driven
    joints
    motor_names : list[str]
    joint_names() list[str]
    joint_positions(motor_centideg: dict[str, float]) dict[str, float]
    joint_rad_to_motor_centideg(motor: str, rad: float) float
    motor_to_joint_rad(motor: str, centideg: float) float
  }
  class MotorPositions {
    mapping
    motors : dict[str, float] | None
    joint_positions() dict[str, float] | None
    update(names: Iterable[str], centideg: Iterable[float]) None
  }
  class MotorTargets {
    centideg : dict
    set(targets: Iterable[tuple[str, float]]) list[str]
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
    motors
    mount
    pib_urdf
    static_tf
  }
  Mount --* PibModelNode : mount
  MotorPositions --* PibModelNode : motors
  MotorTargets --* FakeMotors : targets
  MotorMapping --o MotorPositions : mapping
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `joint_states` | `sensor_msgs/JointState` | in / sim out | Motor positions in centidegrees |
| `pib/joint_states` | `sensor_msgs/JointState` | out | URDF angles in radians, from the first motor message on |
| `robot_description` | `std_msgs/String` | out | Georg base URDF (georg_description) |
| `georg_full/robot_description` | `std_msgs/String` | out | Combined URDF |
| `apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | sim service | Motor targets in radians (sim2d only) |
| `joint_trajectory` | `trajectory_msgs/JointTrajectory` | sim out | Per-motor feedback in radians (sim2d only) |
| volume `georg_robot_model` | `georg_physics.urdf` + `meshes/*.obj` | out | Georg for simulators (`pib_model.physics`) |

## Parameters

| [params.yaml](pib_model/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `model_dir` | string | package share | Converted model directory |
| `mount_xyz`, `mount_rpy` | float arrays | see YAML | pib mount in metres and radians |
| `camera_xyz`, `camera_rpy` | float arrays | see YAML | Camera offset in metres and radians |
| `max_speed_deg_s` | float | 90.0 | Simulated motor speed in degrees per second |
| `poses_file` | string | package config | Named poses and sequences |
| `start_pose` | string | fahren | Pose the fake motors start in |
| `base_mass_kg`, `column_mass_kg` | float | 22.0, 8.0 | Base and column without pib (estimate), image build |

## Run

```bash
./projectctl.bash up sim
PYTHONPATH=packages/pkg_pib_model/pib_model pytest -q packages/pkg_pib_model/pib_model/pib_model/
```
