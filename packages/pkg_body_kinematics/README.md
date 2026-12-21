# pkg_body_kinematics

Checks palm reachability and moves an arm to a target pose using pib SDK inverse kinematics.

Owner: Lenny Kossyk · Status: sim, robot integration pending

- IK checks motor limits. It does not plan a collision-free path.
- [MoveIt 2](body_kinematics/launch/reach_map.launch.py) samples the pib-3d URDF for the reach map. [pib_model](../pkg_pib_model/README.md) publishes the moving frames used for Nav2’s footprint.

## Flow

```mermaid
flowchart LR
    B[Arm client] -->|arm/check_reach, arm/move_to_pose| N(arm)
    T[/tf: target frame to root/] --> N
    N -->|safety/apply_joint_trajectory| G(pkg_safety gate) -->|apply_joint_trajectory| M[Motor driver or simulator]
    M -->|joint_states| N
    U[/pib-3d URDF + config/pib_arms.srdf/] --> R(reachability_map) --> V[/arm/reach_map_right, _left/]
    T --> F(arm_footprint) -->|local_costmap/footprint, global_costmap/footprint| C(Nav2 costmaps)
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class ArmFootprint {
    arm_root
    base_frame
    body : list
    margin_m
    publishers_
    tf_buffer
    tf_listener
    width_m : float
    on_timer() None
  }
  class ArmNode {
    apply
    arms
    arrival : NoneType, tuple[dict[str, float], Future] | None
    base_frame
    motor_rad : dict[str, float]
    move_server
    offset : tuple
    reach_service
    tf_buffer
    tf_listener
    timeout_s
    tolerance_rad
    hold() None
    on_check(request: CheckReach.Request, response: CheckReach.Response)
    on_joint_states(msg: JointState) None
    on_move(goal_handle: ServerGoalHandle) MoveArm.Result
  }
  class Code {
    name
  }
  class Kinematics {
    inverse(xyz: Vector, rpy_rad: Vector | None, initial_guess_rad: list | None)*
  }
  class Motors {
    limits : tuple[tuple[float, float], ...]
    names : tuple[str, ...]
    signs : tuple[float, ...]
  }
  class Solution {
    code
    message : str
    motor_positions : tuple[float, ...]
  }
  Solution --> Code : code
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `arm/check_reach` | `georg_arm_msgs/CheckReach` | service | reachable? reason code, motor angles |
| `arm/move_to_pose` | `georg_arm_msgs/MoveArm` | action | palm to a pose; unreachable = aborted with reason |
| `safety/apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | client | motor targets [rad], through the pkg_safety gate |
| `joint_states` | `sensor_msgs/JointState` | in | motor angles [centidegree] |
| `arm/reach_map_<side>` | `visualization_msgs/MarkerArray` | out | reachable voxels in frame `root` (launch `reach_map`) |
| `local_costmap/footprint`, `global_costmap/footprint` | `geometry_msgs/Polygon` | out | base + arms (`arm_footprint`, launch `footprint:=true`) |

## Parameters

| [params.yaml](body_kinematics/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `base_frame` | str | `root` | TF frame of the pib-3d URDF root |
| `ik_base_offset_m` | float[3] | [0, 0, 0.7731] | `base_frame` origin in the pib-sdk model [m] |
| `flipped_motors` | str[] | two left-arm motors | motor angle = −SDK joint angle |
| `limits_file` | str | `/config/pib_limits.yaml` | motor limits (pkg_pib_model) |
| `move_timeout_s` | float | 10.0 | longest wait for arrival [s] |
| `arrive_tolerance_rad` | float | 0.02 | arrived when all motors are this close [rad] |
| `reach_map.*` (`config/reach_map.yaml`) | | | URDF, tips, motor limits, voxel 0.05 m, step 15° of the map |
| `arm_footprint.*` | | | base rectangle `body_m`, frames below `arm_root_frame`, margin 0.04 m, 2 Hz |

## Run

```bash
./projectctl.bash up sim   # arm + Nav2 footprint; GEORG_ARM_FOOTPRINT=false: footprint off
docker exec body_kinematics /ros_entrypoint.sh ros2 launch body_kinematics reach_map.launch.py side:=right   # reachability map, transient local
pytest packages/pkg_body_kinematics/body_kinematics/body_kinematics
```
