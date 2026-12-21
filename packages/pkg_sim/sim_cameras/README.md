# sim_cameras

Publishes simulated head and chest images on the camera drivers’ ROS topics.

Owner: Lenny Kossyk · Status: in progress

- Head · RGB for the [sim layout](../../pkg_viz/README.md#run). Chest · aligned colour and depth for [YOLO](../../pkg_object_detection/README.md).
- `map_file` selects the scene to render. The simulated camera needs the world geometry to produce the driver's images.
- [Object models](config/params.yaml) map YOLO class names to 3D scans so placed objects appear in camera images.

## Flow

```mermaid
flowchart LR
    truth[/sim/ground_truth/] --> cam(sim_head_camera, sim_chest_camera)
    objects[/sim/objects, sim/world/] --> cam
    tf[/tf/] --> cam
    cam --> head[/oak/rgb/image_raw/compressed/]
    cam --> chest[/chest_camera/color/image_raw/compressed, camera_info, depth/image_raw/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class MujocoScene {
    close() None
    render(position: np.ndarray, rotation: np.ndarray, with_depth: bool) tuple[np.ndarray, np.ndarray | None]
    set_objects(objects: list[SceneObject]) set[str]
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
    image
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
    cut_objects(objects: list[SceneObject], cut_boxes: dict[str, tuple[np.ndarray, np.ndarray]]) None
    render(position: np.ndarray, rotation: np.ndarray, with_depth: bool) tuple[np.ndarray, np.ndarray | None]
    set_objects(objects: list[SceneObject]) set[str]
  }
  ObjectOverlay --* SimCamera : overlay
  MujocoScene --o SimCamera : scene
  SplatScene --o SimCamera : scene
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | ROS type | Direction |
|---|---|---|
| `sim/ground_truth` | nav_msgs/Odometry | in: where Georg really is |
| `sim/world`, `sim/objects` | std_msgs/String, vision_msgs/Detection3DArray | in, latched |
| `oak/rgb/image_raw/compressed` | sensor_msgs/CompressedImage | out |
| `chest_camera/color/image_raw/compressed`, `chest_camera/color/camera_info` | CompressedImage, CameraInfo | out |
| `chest_camera/depth/image_raw` | sensor_msgs/Image 16UC1 [mm] | out |

## Parameters

| [params.yaml](config/params.yaml) | Default | Meaning |
|---|---|---|
| `GEORG_CAMERAS`, `GEORG_CAMERA` | head,chest; splat | Camera list (sections `sim_<name>_camera` in params.yaml); image `splat` (GPU), `engine` (MuJoCo) or `off` |
| `width`, `height`, `hfov_deg`, `rate_hz` | 640, 360; head 69°, 10 Hz; chest 86°, 5 Hz | Image like the real camera |
| `camera_frame`, `base_frame`, `*_topic`, `jpeg_quality` | see params.yaml | Frames and topics like the drivers |
| `depth_range_m` | chest: 0.2–6.0 | Depth image range [m] |
| `mount_frames`, `mount_xyz`, `mount_rpy` | chest: base_link, 1.15 m, 29° down | Camera mount (TF) |
| `object_models` | cup, bowl, cornflakes, sponge | 3D scans the cameras draw objects with (Google Scanned Objects, CC-BY 4.0, Google LLC) |
| `camera_splat` (map YAML key) | none | Splat scene in volume `georg_worlds` (`worlds/<name>/splat.ply`); its objects are cut out and move |

## Run

```bash
./projectctl.bash up sim  # GEORG_CAMERA=engine without NVIDIA GPU
./projectctl.bash logs sim_cameras
pytest packages/pkg_sim/sim_cameras
```
