# sim_engine_mujoco

Simulates drive commands, lidar scans, wheel odometry, objects and the ROS clock.

Owner: Lenny Kossyk · Status: in progress

- `sim2d` · planar base with a separate object list and [fake motors](../../../pkg_pib_model/README.md).
- `mujoco` · full Georg model with simulated pib motors and object physics.

## Flow

```mermaid
flowchart LR
    cmd[/cmd_vel/] --> engine(georg_sim: sim2d or mujoco)
    traj[/apply_joint_trajectory/] -->|mujoco| engine
    ctl[/sim/reset, set_world, set_pose/] --> engine
    engine --> sensors[/lidar1/2/scan, odom/wheel, clock/]
    engine --> truth[/sim/ground_truth, sim/world/]
    engine -->|mujoco| joints[/joint_states, sim/objects/]
    world[/sim/world/] --> objects(sim_objects: sim2d only)
    objects --> list[/sim/objects/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class CommandBuffer {
    current : tuple
    latency : float
    pending : deque[tuple[float, Velocity]]
    timeout : float
    at(now: float) Velocity
    clear() None
    push(now: float, command: Velocity) None
  }
  class Furniture {
    outline : list[Point]
    top_z : float
  }
  class GeorgMuJoCo {
    joint_pub
    objects
    objects_pub
    robot : dict
    on_apply(request: ApplyJointTrajectory.Request, response: ApplyJointTrajectory.Response) ApplyJointTrajectory.Response
    on_set_object(request: SetObject.Request, response: SetObject.Response) SetObject.Response
  }
  class LidarPublisher {
    angles
    mounts
    noise
    pubs
    range_max
    rng : Random
    publish(pose: Pose, rays: Raycast, stamp: Time, period: float) None
  }
  class LooseObjects {
    data
    model
    objects
    sizes
    tops
    current() list[SceneObject]
    request(request: ObjectRequest) None
  }
  class MuJoCoWorld {
    base_ctrl
    base_qpos
    data
    initial : tuple
    laser_body
    mapping
    model
    pose : Pose
    hold(targets: dict[str, float]) None
    motor_centideg() dict[str, float]
    place(pose: Pose) bool
    rays(origin: Point, angles: list[float], limit: float) list[float]
    reset() None
    set_motors(targets: Iterable[tuple[str, float]]) list[str]
    step(velocity: Velocity, dt: float) Velocity
  }
  class ObjectRequest {
    class_id : str
    name : str
    on : str
    x : float
    y : float
    z : float
  }
  class OdometryPublisher {
    clock : NoneType
    noise
    pose
    rng : Random
    static
    truth
    velocity
    wheel
    publish(pose: Pose, velocity: Velocity, dt: float, stamp: Time) None
    publish_mounts(mounts: list[Pose], stamp: Time) None
    publish_wheel(stamp: Time) None
  }
  class PlanarBase {
    pose
    radius : float
    world
    place(pose: Pose) bool
    rays(origin: tuple[float, float], angles: list[float], limit: float) list[float]
    step(velocity: Velocity, dt: float) Velocity
  }
  class Sim2D {
    base
    commands
    last_step
    lidar
    maps_dir : str
    odom
    path : Path
    radius
    reset_server
    scan_period
    slam_reset
    start
    viewer
    world
    world_pub
    worlds_pub
  }
  class SimObjects {
    maps_dir
    objects
    objects_pub
    path : Path
    tops
    on_set_object(request: SetObject.Request, response: SetObject.Response) SetObject.Response
    on_world(msg: String) None
  }
  GeorgMuJoCo --|> Sim2D
  CommandBuffer --* Sim2D : commands
  PlanarBase --* Sim2D : base
  LidarPublisher --* Sim2D : lidar
  LooseObjects --* GeorgMuJoCo : objects
  OdometryPublisher --* Sim2D : odom
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | ROS type | Direction |
|---|---|---|
| `cmd_vel` | geometry_msgs/Twist | in |
| `odom/wheel`, `sim/ground_truth` | nav_msgs/Odometry | out |
| `clock` | rosgraph_msgs/Clock | out |
| `lidar1/scan`, `lidar2/scan` | sensor_msgs/LaserScan | out, like the SICK drivers |
| `apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | service (mujoco) |
| `joint_states` | sensor_msgs/JointState [centideg] | out (mujoco) |
| `sim/reset` | georg_sim_msgs/action/ResetSim | action |
| `slam_toolbox/reset` | slam_toolbox/srv/Reset | client: new map after a reset |
| `sim/set_world` | std_msgs/String | in |
| `sim/world`, `sim/worlds` | std_msgs/String | out |
| `sim/set_pose` | geometry_msgs/PoseWithCovarianceStamped | in: put Georg there (Lichtblick pose estimate) |
| `sim/set_object` | georg_sim_msgs/srv/SetObject | service to place, move or remove an object |
| `sim/objects` | vision_msgs/Detection3DArray | out, latched · all objects with simulated poses in mujoco |

## Parameters

| [params.yaml](config/params.yaml) | Default | Meaning |
|---|---|---|
| `map_file`, `robot_radius_m` | Splat_library.yaml, 0.2 | World and footprint |
| `GEORG_SIMULATOR`, `robot_model_dir`, `start_pose` | sim2d; volume `georg_robot_model`, fahren | `mujoco`: the whole Georg (pkg_pib_model), motors start in this pose |
| `physics_hz`, `scan_hz`, `wheel_odom_hz`, `joint_states_hz`, `objects_hz` | 50, 15, 10, 10, 5 | Update rates |
| `cmd_timeout_s`, `cmd_latency_s` | 0.5, 0 | Simulated controller timing |
| `lidar{1,2}_pose`, `lidar_fov_deg`, `lidar_beams`, `lidar_range_m` | see params.yaml, 240, 241, 25 | Lidar mounts and beams like the SICK TiM5xx |
| `odom_noise`, `lidar_noise_m`, `random_seed` | 0, 0.02, 7 | Repeatable sensor noise |
| `maps_dir` | /root/georg_maps | Worlds for sim/set_world |

## Run

```bash
GEORG_SIMULATOR=mujoco ./projectctl.bash up sim
packages/pkg_sim/validate/check_physics.bash results/$(date +%F)/sim_vase_falls
pytest packages/pkg_sim/sim_engine/mujoco
```
