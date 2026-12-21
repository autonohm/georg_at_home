# sim_worlds

Builds the world the sim runs in (map YAML, splat, InteriorGS apartment with SAGE-3D physics) and checks its files before engines and cameras start; its world classes are used by the other parts.

Owner: Lenny Kossyk · Status: in progress

## Flow

```mermaid
flowchart LR
    hf[(huggingface.co: InteriorGS, SAGE-3D)] -->|HF_TOKEN| prepare(interiorgs_world prepare)
    prepare -->|splat.ply, collision.usd, physics.xml| volume[(volume georg_worlds)]
    prepare -->|interiorgs/scene.yaml| maps[(pkg_slam/maps)]
    maps --> check(world_files)
    volume --> check
    check -->|exit 0: start| parts[sim_engine_mujoco, sim_cameras, sim_perception]
```

## Classes
#Question: wieso geben. wir die yaml map an slam also optional cool aber eig wollen wir ja auch explore package das erledigenlassen. Ps wir brauchen für die Contest nen map editor ? 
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
```
<!-- diagram:end -->

## Interfaces

No ROS node: the container runs once, the other parts wait for its exit code.

| Name | Type | Direction |
|---|---|---|
| `worlds/<name>/` in volume `georg_worlds` | splat.ply, collision.usd, physics.xml | writes |
| `pkg_slam/maps/interiorgs/<scene>.yaml` | map YAML with named rooms | writes |
| `GEORG_MAP` world YAML | map YAML | reads, checks its files |

## Parameters

| Name | Default | Meaning |
|---|---|---|
| `GEORG_MAP` | Splat_library.yaml | World to start; `interiorgs/<scene>.yaml` fetches and builds an apartment |
| `HF_TOKEN` | none | Hugging Face token, the dataset's terms accepted (non-commercial research only, never passed on) |
| `GEORG_SIM_WORLDS_DIR` | ../pkg_slam/maps | Maps folder (world variants of the pkg_eval night run) |
| `scenes` (config/interiorgs_scenes.yaml) | 55 scene ids | Apartments Georg can drive through |

## Run

```bash
GEORG_MAP=interiorgs/0744_841599.yaml ./projectctl.bash up sim  # fetches and builds the apartment once
pytest packages/pkg_sim/sim_worlds
```
