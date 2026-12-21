# pkg_object_memory

Perception for the brain: remembers every object Georg has seen, in the map frame, and lists them on request.

Owner: Lenny Kossyk · Status: sim (detections from pkg_sim), robot needs an OAK-YOLO adapter (REVIEW N23)
Question: wo sehe ich das dann in der karte weil bloß liste bringt nichts er muss auch wissen wo und die frage ist mit rai braucht es das so ? ABer habe mir halt vorgestellt das er an tisch vorbei fährt und dann in der map ich sehe da ist eintisch dann auf tisch teller vase etc. ? 
## Flow

```mermaid
flowchart LR
    D[/perception/detections: pkg_sim or pkg_object_detection/] --> N(object_memory)
    B[brain: task manager] -->|perception/list_objects| N
    N --> C[/perception/objects_cloud: Nav2 costmap/]
```

## Classes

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

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `perception/detections` | `vision_msgs/Detection3DArray` | in | objects in view, map frame |
| `perception/list_objects` | `georg_perception_msgs/ListObjects` | service | remembered objects of some classes, most recent first |
| `perception/forget` | `std_srvs/Trigger` | service | empties the memory (evaluation runs) |
| `perception/objects_cloud` | `sensor_msgs/PointCloud2` | out | remembered objects, map frame (Nav2 `objects_layer`) |

## Parameters

| Name | Type | Default | Meaning |
|---|---|---|---|
| `merge_radius_m` | float | 0.3 | detections of one class closer than this are one object [m] |
| `use_sim_time` | bool | false | launch argument; `true` in profile `sim` |

## Run

```bash
./projectctl.bash up sim   # starts object_memory next to the simulator
cd object_memory && pytest object_memory
```
