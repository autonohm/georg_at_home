# pkg_sim
Simulates Georg's mobile base, lidars, head camera and chest RGB-D camera in a polygon map, a MolmoSpaces house or an InteriorGS apartment; with a GPU the cameras can render a 3D Gaussian Splatting scene.
Owner: Lenny Kossyk · Status: in progress

## Flow

```mermaid
flowchart LR
    drive[twist_limiter] -->|cmd_vel| base[sim2d or simmj]
    base -->|odom, scan, tf, clock| stack[ROS stack]
    base -->|sim/ground_truth| camera[sim_camera]
    model[robot_state_publisher] -->|tf| camera
    camera -->|compressed image| vision[Perception]
    base -->|sim/ground_truth| chest[sim_chest_camera]
    chest -->|colour, depth, camera_info| vision
    base -->|sim/ground_truth| perception[sim_perception]
    objects[sim_objects] -->|sim/objects| perception
    perception -->|perception/detect, locate_object| stack
    bridge[pib_bridge] -->|domain +1: speech| fake[fake_pib_backend]
```

## Classes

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
  class Furniture {
    outline : list[Point]
    top_z : float
  }
  class Item {
    centre : tuple
    footprint : list[Point]
    label : str
    z : tuple[float, float]
  }
  class LidarPublisher {
    center_angles
    lasers
    limits : tuple
    local_angles
    mounts
    noise
    pubs
    rng : Random
    publish(pose: Pose, rays: Raycast, stamp: Time, period: float) None
  }
  class Light {
    diffuse : tuple[float, float, float]
    pos : tuple[float, float, float]
  }
  class MuJoCoBase {
    base_id
    data
    lidar_site
    model
    pose : Pose
    radius
    viewer : NoneType
    world
    place(pose: Pose) bool
    rays(origin: Point, angles: list[float], limit: float) list[float]
    reset() None
    step(velocity: Velocity, dt: float) Velocity
  }
  class MujocoScene {
    close() None
    render(position: np.ndarray, rotation: np.ndarray, with_depth: bool) tuple[np.ndarray, np.ndarray | None]
  }
  class ObjectOverlay {
    close() None
    render(position: np.ndarray, rotation: np.ndarray) tuple[np.ndarray, np.ndarray] | None
    set_objects(objects: list[SceneObject]) None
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
    odom
    pose : Pose
    rng : Random
    static
    tf
    truth
    publish(pose: Pose, velocity: Velocity, dt: float, stamp: Time) None
    publish_mounts(mounts: list[Pose], stamp: Time) None
  }
  class Placement {
    faces_deg : int
    scale : tuple[float, float, float]
  }
  class PlanarBase {
    pose : Pose
    radius : float
    world
    place(pose: Pose) bool
    rays(origin: tuple[float, float], angles: list[float], limit: float) list[float]
    step(velocity: Velocity, dt: float) Velocity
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
    size : tuple[float, float, float]
    x : float
    y : float
    z : float
  }
  class Sim2D {
    base
    commands
    last_step
    lidar
    odom
    path : Path
    radius
    reset_server
    scan_period
    slam_reset
    start : Pose
    viewer
    world
    world_pub
    worlds_pub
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
  class SimMuJoCo {
  }
  class SimObjects {
    objects : list
    objects_pub
    path : Path
    tops
    on_set_object(request: SetObject.Request, response: SetObject.Response) SetObject.Response
    on_world(msg: String) None
  }
  class SimPerception {
    detect_service
    locate_server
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
  class SplatScene {
    close() None
    render(position: np.ndarray, rotation: np.ndarray, with_depth: bool) tuple[np.ndarray, np.ndarray | None]
  }
  class View {
    hfov_rad : float
    occlusion_margin_m : float
    range_m : float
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
    scan(x: float, y: float, yaw: float, n: int, max_range: float) list[float]
  }
  class _MapDumper {
  }
  SimMuJoCo --|> Sim2D
  CommandBuffer --* Sim2D : commands
  PlanarBase --* Sim2D : base
  LidarPublisher --* Sim2D : lidar
  OdometryPublisher --* Sim2D : odom
  ObjectOverlay --* SimCamera : overlay
  View --* SimPerception : view
  World --* SimPerception : world
  World --* Sim2D : world
  MujocoScene --o SimCamera : scene
  SplatScene --o SimCamera : scene
  World --o PlanarBase : world
```
<!-- diagram:end -->

## Interfaces

| Name | ROS type | Direction |
|---|---|---|
| `cmd_vel` | geometry_msgs/Twist | in |
| `odom`, `odom/wheel`, `sim/ground_truth` | nav_msgs/Odometry | out |
| `scan`, `merged_scan`, `lidar{1,2}/scan` | sensor_msgs/LaserScan | out |
| `clock`, `tf`, `tf_static` | rosgraph_msgs/Clock, tf2_msgs/TFMessage | out |
| `sim/reset` | georg_sim_msgs/action/ResetSim | action |
| `sim/set_world`, `sim/world`, `sim/worlds` | std_msgs/String | in, out, out |
| `sim/set_pose` | geometry_msgs/PoseWithCovarianceStamped | in: put Georg there (Lichtblick pose estimate) |
| `sim/set_object`, `sim/objects` | georg_sim_msgs/srv/SetObject, vision_msgs/Detection3DArray | service: put/move/remove an object (cup on a table); out latched: all objects |
| `oak/rgb/image_raw/compressed` | sensor_msgs/CompressedImage | out |
| `chest_camera/color/image_raw/compressed`, `…/color/camera_info` | CompressedImage, CameraInfo | out, opt-in |
| `chest_camera/depth/image_raw` | sensor_msgs/Image 16UC1 [mm] | out, opt-in |
| `perception/detect` | georg_perception_msgs/srv/Detect | service: scene objects in view |
| `perception/locate_object` | georg_perception_msgs/action/LocateObject | action |
| `perception/detections` | vision_msgs/msg/Detection3DArray | out, 2 Hz: scene objects in view (map) |
| `/play_audio_from_speech`, `/record_audio` | pib-backend `datatypes` | fake pib-backend, domain +1 |

## Parameters

| Name | Default in sim | Meaning |
|---|---|---|
| `map_file`, `robot_radius_m` | Splat_library.yaml, 0.2 | World and footprint |
| `physics_hz`, `scan_hz`, `lidar_mode` | 50, 10, robot | Update rates and sensor placement |
| `cmd_timeout_s`, `cmd_latency_s` | 0.5, 0 | Simulated controller timing |
| `odom_noise`, `lidar_noise_m`, `random_seed` | 0, 0.02, 7 | Repeatable sensor noise |
| `width`, `height`, `hfov_deg`, `rate_hz`; `image_topic`, `depth_topic`, `info_topic` | 640, 360, 69, 10; head: OAK topic, off, off | Head camera settings and outputs |
| `mount_frames`, `mount_xyz`, `mount_rpy` | chest: base_link, 1.15 m, 29° down | Camera mount (TF) |
| `object_models` | cup, bowl, cornflakes, sponge | 3D scans the cameras draw objects with (Google Scanned Objects, CC-BY 4.0, Google LLC) |
| `camera_splat` (map YAML key) | none | Splat scene (.ply in `assets/splats`) for the cameras; off with `GEORG_CAMERA=mujoco` |
| `GEORG_MAP=interiorgs/<scene>.yaml`, `HF_TOKEN` | none | InteriorGS apartment with named rooms, fetched and built by the `worlds` service (non-commercial research only, never passed on) |
| `range_m`, `occlusion_margin_m`, `stream_period_s` | 4.0, 0.8, 0.5 | What sim_perception detects, period of perception/detections [s] |
| `listen_replies` | see params.yaml | Scripted answers of the fake pib-backend |

## Run

```bash
./projectctl.bash up sim  # splat world and cameras (NVIDIA GPU); GEORG_CAMERA=mujoco without GPU; GEORG_MAP=interiorgs/0744_841599.yaml: apartment
docker run --rm -v $PWD/packages/pkg_sim/assets/molmo:/root/molmo -v $PWD/packages/pkg_slam/maps:/root/georg_maps sim python3 -m georg_sim.molmo_world fetch /root/molmo  # then: build /root/molmo /root/georg_maps --seed 1
GEORG_MAP=Molmo_val_10_s1.yaml GEORG_CHEST_CAMERA=true ./projectctl.bash up sim  # arena with THOR furniture: after fetch, sim python3 -m georg_sim.arena_world /root/molmo /root/georg_maps /ws/install/georg_sim/share/georg_sim/config/arena_furniture.yaml, then GEORG_MAP=Arena_AtHome_thor.yaml
```
