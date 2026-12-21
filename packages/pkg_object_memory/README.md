# pkg_object_memory

Merges repeated detections into a list of objects with positions in the map.

Owner: Lenny Kossyk · Status: sim, robot OAK adapter pending

- [Detection](../pkg_object_detection/README.md) reports what is visible now. Memory keeps earlier observations for queries and Nav2.
- In [Lichtblick](../pkg_viz/README.md#run), add `/perception/objects_cloud` to a 3D panel with frame `map`. Use `list_objects` for names.

## Flow

```mermaid
flowchart LR
    D[/perception/detections: pkg_sim or pkg_object_detection/] --> N(object_memory)
    B[Task manager] -->|perception/list_objects| N
    N --> C[/perception/objects_cloud: Nav2 costmap/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class ObjectMemory {
    cloud
    memory : list[Remembered]
    radius_m
    on_detections(msg: Detection3DArray) None
    on_forget(_request: Trigger.Request, response: Trigger.Response) Trigger.Response
    on_list_objects(request: ListObjects.Request, response: ListObjects.Response) ListObjects.Response
  }
  class Observation {
    class_id : str
    stamp_s : float
    x : float
    y : float
    z : float
  }
  class Remembered {
    class_id : str
    count : int
    last_seen_s : float
    x : float
    y : float
    z : float
  }
  ObjectMemory --> Remembered : memory
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `perception/detections` | `vision_msgs/Detection3DArray` | in | objects in view, map frame |
| `perception/list_objects` | `georg_perception_msgs/ListObjects` | service | remembered objects of some classes, most recent first |
| `perception/forget` | `std_srvs/Trigger` | service | empties the memory (evaluation runs) |
| `perception/objects_cloud` | `sensor_msgs/PointCloud2` | out | remembered objects, map frame (Nav2 `objects_layer`) |

## Parameters

| [params.yaml](object_memory/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `merge_radius_m` | float | 0.3 | detections of one class closer than this are one object [m] |
| `use_sim_time` | bool | false | launch argument; `true` in profile `sim` |

## Run

```bash
./projectctl.bash up sim   # starts object_memory next to the simulator
pytest packages/pkg_object_memory/object_memory/object_memory
```
