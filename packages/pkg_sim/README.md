# pkg_sim

Replaces Georg’s hardware drivers so the same ROS stack runs in a simulated world.

Owner: Lenny Kossyk · Status: in progress

## Parts

Each part runs in its own container in Compose project `pkg_sim`. [Simulation checks](validate/) cover all parts.

| Part | Purpose |
|---|---|
| [sim_worlds](sim_worlds/README.md) | Builds and checks the worlds (map YAML, splat, InteriorGS apartment) before the sim starts |
| [sim_engine_mujoco](sim_engine/mujoco/README.md) | Simulates the base, lidars, odometry, clock and objects, plus motors in `mujoco` |
| [sim_cameras](sim_cameras/README.md) | Head and chest camera images (splat, MuJoCo or off), like the camera drivers |
| [sim_perception](sim_perception/README.md) | Answers the perception interfaces from the sim's objects (`GEORG_PERCEPTION=sim_coordinates`) |
| [sim_pib_backend](sim_pib_backend/README.md) | Plays back scripted replies for speech and listening |

## Flow

**Driving and perception**

```mermaid
flowchart TB
    worlds[sim_worlds] -->|map YAML| engine[sim_engine_mujoco]
    drive[Drive] -->|cmd_vel| engine
    engine -->|lidar scans, odom/wheel, clock| stack[ROS stack]
    engine -->|pose, objects| cameras[Head and chest cameras]
    cameras -->|RGB and depth| yolo[Object detection]
    engine -.->|sim_coordinates only| objects[sim_perception]
    objects -->|detections, detect, locate_object| stack
    yolo -->|detections, detect, locate_object| stack
```

**Arms, model and speech**

```mermaid
flowchart TB
    bridge[pib_bridge] -->|speech and listening| audio[sim_pib_backend]
    poses[Pose client] -->|pib/pose| bridge
    bridge -->|safety/apply_joint_trajectory| gate[motion_gate]
    arm[Arm IK or face follow] -->|safety/apply_joint_trajectory| gate
    gate -->|apply_joint_trajectory| motors{GEORG_SIMULATOR}
    motors -->|sim2d| fake[pib_model fake motors]
    motors -->|mujoco| physics[MuJoCo motors]
    fake -->|joint_states| model[pib_model]
    physics -->|joint_states| model
    model -->|pib/joint_states| tf[robot_state_publisher]
    tf -->|tf| camera[Camera frames]
    model -->|georg_full/robot_description| view[Lichtblick]
```

- [pib_model](../pkg_pib_model/README.md) supplies the physics model and converts motor feedback to joint angles.
- [Named poses](../pkg_pib_bridge/README.md) use the simulated motors. The [legacy gesture SDK service](../pkg_gestures/README.md) runs only on the robot.

## Run

1. Set `GEORG_MAP` in [`.env`](../../.env.example) · polygon map, `Splat_library.yaml` or `interiorgs/0744_841599.yaml`.
2. Run `./projectctl.bash up sim` and open [Lichtblick → sim](../pkg_viz/README.md#run).
3. For live code and config changes use `./projectctl.bash watch sim`.

| Setting | [.env.example](../../.env.example) | Alternative |
|---|---|---|
| `GEORG_SIMULATOR` | `sim2d` | `mujoco` for full-body and object physics |
| `GEORG_CAMERA` | `splat` (NVIDIA GPU) | `engine` without NVIDIA, `off` without images |
| `GEORG_PERCEPTION` | `sim_coordinates` (world objects) | `camera` for YOLO on chest images |
