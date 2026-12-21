# pkg_sim
Simulates Georg's mobile base, lidars, head camera and chest RGB-D camera in a polygon map or an InteriorGS apartment; with a GPU the cameras can render a 3D Gaussian Splatting scene.
Owner: Lenny Kossyk · Status: in progress

Parts (one ROS package and container each, compose project `pkg_sim`): `sim_worlds` · `sim_engine/mujoco` · `sim_cameras` · `sim_perception` · `sim_pib_backend`.

## Flow

```mermaid
flowchart LR
    worlds[sim_worlds] -->|world YAML| base
    drive[twist_limiter] -->|cmd_vel| base[sim_engine_mujoco: sim2d or mujoco]
    base -->|lidar1/2/scan, odom/wheel, clock| stack[ROS stack]
    stack -->|apply_joint_trajectory| base
    base -->|joint_states: mujoco| stack
    base -->|sim/ground_truth, sim/objects| camera[sim_head_camera]
    model[robot_state_publisher] -->|tf| camera
    camera -->|compressed image| vision[Perception]
    base -->|sim/ground_truth, sim/objects| chest[sim_chest_camera]
    chest -->|colour, depth, camera_info| vision
    base -->|sim/ground_truth| perception[sim_perception]
    base -->|sim/objects: mujoco, else sim_objects| perception
    perception -->|perception/detect, locate_object| stack
    bridge[pib_bridge] -->|domain +1: speech| fake[fake_pib_backend]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class Box {
    centre : tuple[float, float, float]
    half : tuple[float, float, float]
    yaw : float
  }
  class Item {
    centre : tuple
    footprint : list[Point]
    label : str
    z : tuple[float, float]
  }
  class Pose {
    x : float
    y : float
    yaw : float
    advance(velocity: Velocity, dt: float) 'Pose'
  }
  class SceneObject {
    category : str
    name : str
    orientation : tuple[float, float, float, float]
    size : tuple[float, float, float]
    x : float
    y : float
    z : float
  }
  class World {
    boundary : list[Point]
    objects : dict
    segments : list[Segment]
    solids : list[list[Point]]
    walls : list[list[Point]]
    from_yaml(path: str) 'World'
    is_free(p: Point, radius: float) bool
    raycast(origin: Point, angle: float, max_range: float) float
    raycast_many(origin: Point, angles: Sequence[float], max_range: float) list[float]
  }
  class _MapDumper {
  }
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
  class MujocoScene {
    close() None
    render(position: np.ndarray, rotation: np.ndarray, with_depth: bool) tuple[np.ndarray, np.ndarray | None]
  }
  class ObjectOverlay {
    close() None
    render(position: np.ndarray, rotation: np.ndarray) tuple[np.ndarray, np.ndarray] | None
    set_objects(objects: list[SceneObject]) None
  }
  class SimCamera {
    base_frame
    base_pose : NoneType, tuple
    depth_pub
    depth_range
    frame
    height
    hfov
    info_pub
    map_file : str
    maps_dir
    overlay
    pub
    quality
    scene : NoneType
    static_tf
    tf_buffer
    tf_listener
    vfov
    width
    destroy_node() None
  }
  class SplatScene {
    close() None
    render(position: np.ndarray, rotation: np.ndarray, with_depth: bool) tuple[np.ndarray, np.ndarray | None]
  }
  ObjectOverlay --* SimCamera : overlay
  MujocoScene --o SimCamera : scene
  SplatScene --o SimCamera : scene
  class SimPerception {
    detect_service
    locate_server
    maps_dir
    objects : list[SceneObject]
    path : Path
    pose : Pose | None
    stream
    view
    world
    on_detect(request: Detect.Request, response: Detect.Response) Detect.Response
    on_locate(goal_handle: ServerGoalHandle) LocateObject.Result
    on_objects(msg: Detection3DArray) None
    on_stream_timer() None
    on_truth(msg: Odometry) None
    on_world(msg: String) None
  }
  class View {
    hfov_rad : float
    occlusion_margin_m : float
    range_m : float
  }
  View --* SimPerception : view
  class FakePibBackend {
    heard_pub
    next_reply : int
    record_server
    replies : list
    say_service
    spoken_pub
    on_record(goal_handle: ServerGoalHandle) RecordAudio.Result
    on_speak(request: PlayAudioFromSpeech.Request, response: PlayAudioFromSpeech.Response) PlayAudioFromSpeech.Response
  }
```
<!-- diagram:end -->

## Interfaces

| Name | ROS type | Direction |
|---|---|---|
| `cmd_vel` | geometry_msgs/Twist | in |
| `odom/wheel`, `sim/ground_truth`; `clock` | nav_msgs/Odometry; rosgraph_msgs/Clock | out (scan merging, rf2o: pkg_slam) |
| `lidar{1,2}/scan` | sensor_msgs/LaserScan | out, like the SICK drivers |
| `apply_joint_trajectory`, `joint_states` | pib-backend `datatypes`, sensor_msgs/JointState [centideg] | mujoco: pib's motors (else fake_pib_motors) |
| `sim/reset` | georg_sim_msgs/action/ResetSim | action |
| `sim/set_world`, `sim/world`, `sim/worlds` | std_msgs/String | in, out, out |
| `sim/set_pose` | geometry_msgs/PoseWithCovarianceStamped | in: put Georg there (Lichtblick pose estimate) |
| `sim/set_object`, `sim/objects` | georg_sim_msgs/srv/SetObject, vision_msgs/Detection3DArray | service: put/move/remove an object (cup on a table); out latched: all objects, mujoco with simulated pose |
| `oak/rgb/image_raw/compressed` | sensor_msgs/CompressedImage | out |
| `chest_camera/color/image_raw/compressed`, `…/color/camera_info` | CompressedImage, CameraInfo | out |
| `chest_camera/depth/image_raw` | sensor_msgs/Image 16UC1 [mm] | out |
| `perception/detect` | georg_perception_msgs/srv/Detect | service: scene objects in view |
| `perception/locate_object` | georg_perception_msgs/action/LocateObject | action |
| `perception/detections` | vision_msgs/msg/Detection3DArray | out, 2 Hz: scene objects in view (map) |
| `/play_audio_from_speech`, `/record_audio` | pib-backend `datatypes` | fake pib-backend, domain +1 |

## Parameters

| Name | Default in sim | Meaning |
|---|---|---|
| `map_file`, `robot_radius_m` | Splat_library.yaml, 0.2 | World and footprint |
| `physics_hz`, `scan_hz`, `wheel_odom_hz` | 50, 15, 10 | Update rates |
| `GEORG_SIMULATOR`; `robot_model_dir`, `start_pose` | sim2d; volume `georg_robot_model`, fahren | `mujoco`: the whole Georg (pkg_pib_model), motors start in this pose |
| `cmd_timeout_s`, `cmd_latency_s` | 0.5, 0 | Simulated controller timing |
| `odom_noise`, `lidar_noise_m`, `random_seed` | 0, 0.02, 7 | Repeatable sensor noise |
| `GEORG_CAMERAS`, `GEORG_CAMERA`; `width`, `height`, `hfov_deg`, `rate_hz`, `*_topic` | head,chest, splat; per camera in params.yaml | Camera list (sections `sim_<name>_camera`, topics like the drivers); image `splat` (GPU), `engine` (MuJoCo) or `off` |
| `mount_frames`, `mount_xyz`, `mount_rpy` | chest: base_link, 1.15 m, 29° down | Camera mount (TF) |
| `object_models` | cup, bowl, cornflakes, sponge | 3D scans the cameras draw objects with (Google Scanned Objects, CC-BY 4.0, Google LLC) |
| `camera_splat` (map YAML key) | none | Splat scene for the cameras, in volume `georg_worlds` (`worlds/<name>/splat.ply`); `sim_worlds` stops the start when it is missing; its objects are cut out and move |
| `GEORG_MAP=interiorgs/<scene>.yaml`, `HF_TOKEN` | none | InteriorGS apartment with named rooms and its SAGE-3D `physics.xml` (furniture, loose objects), fetched and built by `sim_worlds` (non-commercial research only, never passed on) |
| `range_m`, `occlusion_margin_m`, `stream_period_s` | 4.0, 0.8, 0.5 | What sim_perception detects, period of perception/detections [s] |
| `listen_replies` | see params.yaml | Scripted answers of the fake pib-backend |

## Run

```bash
./projectctl.bash up sim  # splat world and cameras (NVIDIA GPU); GEORG_CAMERA=engine without GPU; GEORG_MAP=interiorgs/0744_841599.yaml: apartment
```
