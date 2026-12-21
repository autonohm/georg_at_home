# pkg_object_detection

Finds objects with our YOLO model (26 household classes) in the chest RGB-D camera and answers
Georg's perception interfaces with their 3D positions in the map frame. Also holds the model
(`Modell/`) and its install into the pib-backend camera on the OAK-D (`pib_backend/`).

Owner: Lenny Kossyk · Status: sim (chest camera of pkg_sim); robot needs the chest camera driver

## Flow
Question: was mit den vlm capabilitys von rai zum nochmal prüfen ob die yolo richti sieht bsp. zudem genauerer name fürs yolo modell und noch frage eher wegen memory macht es sinn RAI eine aufnahme zugeben das es nochmal was nachschauen kann. BSp prüfung ob object memeory das yolo erkannte object wirklich das ist laut vlm da generell auch wie kann das vlm genutzt werden oder noch andere modelle für perception ?  AUch bei memeor yscores und box und alles das man das mit abspeichert ? 
Question: was ist brain ? 

```mermaid
flowchart LR
    C[/chest_camera color + depth + camera_info/] --> Y(yolo_ros: our ONNX model, depth to 3D)
    Y -->|yolo/chest/detections_3d| N(object_detection)
    N --> D[/perception/detections/]
    B[brain] -->|perception/detect, perception/locate_object| N
    P[/detections/coco, detections/georg: pib-backend/] --> S(scene_description)
    R[mission_runner] -->|perception/describe_scene| S
```

## Classes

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

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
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

| Name | Type | Default | Meaning |
|---|---|---|---|
| `min_score` | float | 0.5 | lowest reported confidence |
| `max_size_m` | float | 0.6 | larger 3D boxes hit the background: dropped [m] |
| `max_age_s` | float | 1.0 | `perception/detect` answers with detections this young [s] |
| `default_locate_timeout_s` | float | 10.0 | `locate_object` goals with timeout 0 [s] |
| `config/yolo.yaml` | file | | yolo_ros: model, camera topics, threshold, target frame |
| `scene_description.model_ids` | list | `[coco, georg]` | pib-backend models it listens to |
| `scene_description.window_s` / `min_score` / `max_position_labels` | float / float / int | 1.5 / 0.5 / 2 | frames used [s], lowest score, labels with a position |

## Run

```bash
GEORG_CAMERAS=head,chest GEORG_PERCEPTION=camera ./projectctl.bash up sim   # instead of sim_perception
cd object_detection && pytest object_detection
```
