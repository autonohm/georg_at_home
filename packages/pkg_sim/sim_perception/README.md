# sim_perception

Reports visible objects directly from the simulated world when `GEORG_PERCEPTION=sim_coordinates`.

Owner: Lenny Kossyk · Status: in progress

- [Visibility](sim_perception/perception.py) checks range and viewing angle, then casts a ray towards each object. A nearer wall hides it beyond the occlusion margin.
- [`.env.example`](../../../.env.example) selects this mode. Choose `camera` for the [YOLO pipeline](../../pkg_object_detection/README.md).

## Flow

```mermaid
flowchart LR
    truth[/sim/ground_truth/] --> node(sim_perception)
    objects[/sim/objects, sim/world/] --> node
    node --> detect[/perception/detect/]
    node --> locate[/perception/locate_object/]
    node --> stream[/perception/detections/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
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
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | ROS type | Direction |
|---|---|---|
| `sim/ground_truth` | nav_msgs/Odometry | in |
| `sim/world`, `sim/objects` | std_msgs/String, vision_msgs/Detection3DArray | in, latched |
| `perception/detect` | georg_perception_msgs/srv/Detect | service: scene objects in view |
| `perception/locate_object` | georg_perception_msgs/action/LocateObject | action |
| `perception/detections` | vision_msgs/msg/Detection3DArray | out, 2 Hz: scene objects in view (map) |

## Parameters

| [params.yaml](config/params.yaml) | Default | Meaning |
|---|---|---|
| `GEORG_PERCEPTION` | sim_coordinates | Compose profile for this part |
| `hfov_deg`, `range_m` | 69.0, 4.0 | Field of view like the head camera, farther objects are not seen [m] |
| `occlusion_margin_m` | 0.8 | Objects stand inside their table polygon [m] |
| `stream_period_s` | 0.5 | Period of perception/detections [s] |

## Run

```bash
GEORG_PERCEPTION=sim_coordinates ./projectctl.bash up sim
pytest packages/pkg_sim/sim_perception
```
