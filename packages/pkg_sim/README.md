# pkg_sim

Simulates Georg's mobile base, lidars, head camera and chest RGB-D camera in a polygon map or an InteriorGS apartment; with a GPU the cameras can render a 3D Gaussian Splatting scene.

Owner: Lenny Kossyk · Status: in progress

## Parts

One ROS package and container each, compose project `pkg_sim`; checks for all parts in `validate/`.

| Part | Purpose |
|---|---|
| [sim_worlds](sim_worlds/README.md) | Builds and checks the worlds (map YAML, splat, InteriorGS apartment) before the sim starts |
| [sim_engine_mujoco](sim_engine/mujoco/README.md) | Drives the base, lidars, odometry, clock and objects; `mujoco`: the whole Georg with pib's motors |
| [sim_cameras](sim_cameras/README.md) | Head and chest camera images (splat, MuJoCo or off), like the camera drivers |
| [sim_perception](sim_perception/README.md) | Answers the perception interfaces from the sim's objects (`GEORG_PERCEPTION=sim_coordinates`) |
| [sim_pib_backend](sim_pib_backend/README.md) | Fake pib-backend for speech in pib-backend's own domain |

## Flow
# Question: fehlt hir nicht auch noch das pib_model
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

## Run

```bash
./projectctl.bash up sim  # splat world and cameras (NVIDIA GPU); GEORG_CAMERA=engine without GPU; GEORG_MAP=interiorgs/0744_841599.yaml: apartment
./projectctl.bash watch sim  # changed code and config reach the running containers
```
