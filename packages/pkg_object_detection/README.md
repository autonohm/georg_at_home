# pkg_object_detection

Locates 26 household object classes in the map using chest RGB-D images and YOLOv8n.

Owner: Lenny Kossyk · Status: sim, robot needs a chest camera driver

- [Chest pipeline](object_detection/config/yolo.yaml) · `georg_yolov8n_26.onnx` → 2D boxes → depth → 3D detections for [memory](../pkg_object_memory/README.md).
- [OAK-D installation](pib_backend/README.md) · the backend uses a separate export of the [model](Modell/) for scene descriptions.

## Flow

```mermaid
flowchart LR
    C[/chest_camera color + depth + camera_info/] --> Y[yolo_ros with YOLOv8n and depth]
    Y -->|yolo/chest/detections_3d| N(object_detection)
    N --> D[/perception/detections/]
    B[Perception client] -->|perception/detect, perception/locate_object| N
    P[/pib-backend detections/] --> S(scene_description)
    R[mission_runner] -->|perception/describe_scene| S
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class ObjectDetection {
    default_timeout_s
    detect_service
    locate_server
    max_age_s
    max_size_m
    min_score
    searches : dict[bytes, tuple[str, Future]]
    seen : list[Seen]
    stream
    on_cancel(goal_handle: ServerGoalHandle) CancelResponse
    on_detect(request: Detect.Request, response: Detect.Response) Detect.Response
    on_detections(msg: DetectionArray) None
    on_locate(goal_handle: ServerGoalHandle) LocateObject.Result
  }
  class Placed {
    class_id : str
    x : float
    y : float
    z : float
  }
  class SceneDescription {
    frames : dict[str, deque]
    max_labels
    min_score
    window_s
    on_describe_scene(request: DescribeScene.Request, response: DescribeScene.Response) DescribeScene.Response
  }
  class Seen {
    class_id : str
    position : tuple
    score : float
    size : tuple
    stamp_s : float
  }
  ObjectDetection --> Seen : seen
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `chest_camera/color/image_raw/compressed` | `sensor_msgs/CompressedImage` | in | JPEG input to the republisher |
| `chest_camera/color/image_raw` | `sensor_msgs/Image` | in | colour image (sim: republished from `…/compressed`) |
| `chest_camera/depth/image_raw` | `sensor_msgs/Image` | in | depth 16UC1 [mm], aligned to colour |
| `chest_camera/color/camera_info` | `sensor_msgs/CameraInfo` | in | intrinsics |
| `perception/detections` | `vision_msgs/Detection3DArray` | out | objects in view, map frame |
| `perception/detect` | `georg_perception_msgs/Detect` | service | objects in view now |
| `perception/locate_object` | `georg_perception_msgs/LocateObject` | action | waits until a class is in view |
| `yolo/chest/debug_image/compressed` | `sensor_msgs/CompressedImage` | out | image with boxes |
| `/detections/<model>` | `datatypes/DetectionArray` | in | pib-backend camera detections (scene_description) |
| `perception/describe_scene` | `georg_perception_msgs/DescribeScene` | service | sentence about the last `window_s` of a model |

## Parameters

| [params.yaml](object_detection/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `min_score` | float | 0.5 | lowest reported confidence |
| `max_size_m` | float | 0.6 | larger 3D boxes hit the background: dropped [m] |
| `max_age_s` | float | 1.0 | `perception/detect` answers with detections this young [s] |
| `default_locate_timeout_s` | float | 10.0 | `locate_object` goals with timeout 0 [s] |
| `config/yolo.yaml` | file | | yolo_ros: model, camera topics, threshold, target frame |
| `scene_description.model_ids` | list | `[yolov6n_coco_640x640, georg_yolov8n_26]` | pib-backend models it listens to |
| `scene_description.window_s` / `min_score` / `max_position_labels` | float / float / int | 1.5 / 0.5 / 2 | frames used [s], lowest score, labels with a position |

## Run

Select [Lichtblick → agent](../pkg_viz/README.md#run) to inspect the bounding boxes.

```bash
GEORG_CAMERAS=head,chest GEORG_PERCEPTION=camera ./projectctl.bash up sim   # instead of sim_perception
pytest packages/pkg_object_detection/object_detection/object_detection
```
