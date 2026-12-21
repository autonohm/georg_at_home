# Georg Dahoam

ROS 2 software for AutonOhm’s mobile robot Georg.

[Quick start](#usage) · [Lichtblick](packages/pkg_viz/README.md#run) · [Simulation](packages/pkg_sim/README.md) · [Missions](packages/pkg_mission_runner/README.md) · [Code rules](AGENTS.md)

## Overview

- Read a solid arrow from publisher to subscriber. A dashed arrow goes from caller to service, action or external system.
- The graph includes alternative drivers for simulation and hardware. Follow a package link below it for the internal flow.

<!-- overview:start -->
```mermaid
flowchart TB
    subgraph area_0["Driving and map"]
        pkg_drive["drive"]
        pkg_slam["slam"]
        pkg_nav2["nav2"]
        pkg_explore["explore"]
        pkg_safety["safety"]
    end
    subgraph area_1["Perception"]
        pkg_object_detection["object_detection"]
        pkg_object_memory["object_memory"]
    end
    subgraph area_2["Brain"]
        pkg_task_manager["task_manager"]
        pkg_mission_runner["mission_runner"]
    end
    subgraph area_3["Arm and body"]
        pkg_body_kinematics["body_kinematics"]
        pkg_pib_model["pib_model"]
        pkg_gestures["gestures"]
        pkg_pib_bridge["pib_bridge"]
        pkg_face_ui["face_ui"]
    end
    subgraph area_4["Sim and evaluation"]
        pkg_sim["sim"]
        pkg_replay["replay"]
        pkg_eval["eval"]
    end
    subgraph area_5["Tools"]
        pkg_viz["viz"]
        pkg_examples["examples"]
        pkg_interfaces["interfaces"]
        docker_base_image["docker_base_image"]
    end
    subgraph outside["Outside the repo"]
        pib_backend[/"pib-backend: servos, OAK-D camera, audio"/]
        hardware[/"Hardware: lidars, motor control (CAN)"/]
        ollama[/"Ollama on the host: LLM qwen3:8b"/]
    end
    pkg_body_kinematics -->|"global_costmap/footprint<br>local_costmap/footprint"| pkg_nav2
    pkg_body_kinematics -.->|"safety/apply_joint_trajectory"| pkg_safety
    pkg_drive -->|"cmd_vel"| pkg_sim
    pkg_eval -.->|"perception/forget"| pkg_object_memory
    pkg_eval -->|"sim/set_world"| pkg_sim
    pkg_eval -.->|"instruct"| pkg_task_manager
    pkg_explore -.->|"navigate_to_pose"| pkg_nav2
    pkg_gestures -.->|"safety/apply_joint_trajectory"| pkg_safety
    pkg_mission_runner -.->|"start_model<br>stop_model"| pib_backend
    pkg_mission_runner -.->|"pib_gestures_interface"| pkg_gestures
    pkg_mission_runner -.->|"navigate_to_pose<br>spin"| pkg_nav2
    pkg_mission_runner -.->|"perception/describe_scene"| pkg_object_detection
    pkg_mission_runner -.->|"audio/listen<br>speech/speak"| pkg_pib_bridge
    pkg_mission_runner -->|"mission_runner/heartbeat"| pkg_safety
    pkg_mission_runner -.->|"places/get_pose"| pkg_task_manager
    pkg_nav2 -->|"cmd_vel/nav"| pkg_drive
    pkg_nav2 -->|"global_costmap/costmap"| pkg_explore
    pkg_nav2 -->|"cmd_vel/nav"| pkg_safety
    pkg_object_detection -->|"perception/detections"| pkg_object_memory
    pkg_object_memory -->|"perception/objects_cloud"| pkg_nav2
    pkg_pib_bridge -.->|"safety/apply_joint_trajectory"| pkg_safety
    pkg_pib_bridge -.->|"play_audio_from_speech<br>record_audio"| pkg_sim
    pkg_pib_model -->|"joint_states"| pkg_body_kinematics
    pkg_pib_model -->|"georg_full/robot_description"| pkg_viz
    pkg_safety -.->|"apply_joint_trajectory"| pib_backend
    pkg_safety -->|"safety/velocity_lock"| pkg_drive
    pkg_safety -.->|"apply_joint_trajectory"| pkg_pib_model
    pkg_safety -.->|"apply_joint_trajectory"| pkg_sim
    pkg_safety -->|"safety/motion_decisions"| pkg_task_manager
    pkg_sim -->|"joint_states"| pkg_body_kinematics
    pkg_sim -->|"chest_camera/color/camera_info<br>chest_camera/color/image_raw/compressed<br>chest_camera/depth/image_raw"| pkg_object_detection
    pkg_sim -->|"perception/detections"| pkg_object_memory
    pkg_sim -->|"joint_states"| pkg_pib_model
    pkg_sim -->|"lidar1/scan<br>lidar2/scan"| pkg_slam
    pkg_sim -->|"oak/rgb/image_raw/compressed"| pkg_viz
    pkg_slam -->|"map"| pkg_explore
    pkg_slam -->|"map<br>merged_scan<br>odom/lidar"| pkg_nav2
    pkg_slam -->|"map"| pkg_viz
    pkg_task_manager -.->|"pib_gestures_interface"| pkg_gestures
    pkg_task_manager -.->|"mission_runner/run_tree"| pkg_mission_runner
    pkg_task_manager -.->|"navigate_to_pose<br>spin"| pkg_nav2
    pkg_task_manager -.->|"perception/detect<br>perception/locate_object"| pkg_object_detection
    pkg_task_manager -.->|"perception/list_objects"| pkg_object_memory
    pkg_task_manager -.->|"audio/listen<br>speech/speak"| pkg_pib_bridge
    pkg_task_manager -->|"task_manager/heartbeat"| pkg_safety
    pkg_task_manager -.->|"perception/detect<br>perception/locate_object"| pkg_sim
    pkg_viz -->|"cmd_vel/teleop_raw"| pkg_drive
    pkg_drive -.->|"drive commands (CAN)"| hardware
    hardware -.->|"lidar scans"| pkg_slam
    pkg_pib_bridge -.->|"speech, audio"| pib_backend
    pkg_gestures -.->|"gestures (pib SDK)"| pib_backend
    pkg_object_detection -.->|"own YOLO (install script)"| pib_backend
    pkg_task_manager -.->|"RAI-Agent"| ollama
```

| Package | Area | Purpose | Owner |
|---|---|---|---|
| [pkg_drive](packages/pkg_drive/README.md) | Driving and map | Selects joystick or Nav2 commands and limits wheel speed and acceleration. | Lenny Kossyk |
| [pkg_slam](packages/pkg_slam/README.md) | Driving and map | Combines two lidar scans to estimate motion and build the map used by [Nav2](packages/pkg_slam/../pkg_nav2/README.md). | Unassigned |
| [pkg_nav2](packages/pkg_nav2/README.md) | Driving and map | Plans a route to a goal and sends velocity commands to [drive](packages/pkg_nav2/../pkg_drive/README.md). | Unassigned |
| [pkg_explore](packages/pkg_explore/README.md) | Driving and map | Sends Nav2 to frontiers where mapped free space meets unknown space. | Lenny Kossyk |
| [pkg_safety](packages/pkg_safety/README.md) | Driving and map | Controls Nav2’s velocity lock and checks joint requests sent through the motion gate. | Lenny Kossyk |
| [pkg_object_detection](packages/pkg_object_detection/README.md) | Perception | Locates 26 household object classes in the map using chest RGB-D images and YOLOv8n. | Lenny Kossyk |
| [pkg_object_memory](packages/pkg_object_memory/README.md) | Perception | Merges repeated detections into a list of objects with positions in the map. | Lenny Kossyk |
| [pkg_task_manager](packages/pkg_task_manager/README.md) | Brain | Starts a predefined XML mission or lets the RAI agent choose tools for an instruction. | Lenny Kossyk |
| [pkg_mission_runner](packages/pkg_mission_runner/README.md) | Brain | Executes BehaviorTree.CPP XML missions by calling ROS actions and services. | Lenny Kossyk |
| [pkg_body_kinematics](packages/pkg_body_kinematics/README.md) | Arm and body | Checks palm reachability and moves an arm to a target pose using pib SDK inverse kinematics. | Lenny Kossyk |
| [pkg_pib_model](packages/pkg_pib_model/README.md) | Arm and body | Combines Georg’s base and pib into one robot model for simulation and Lichtblick. | Lenny Kossyk |
| [pkg_gestures](packages/pkg_gestures/README.md) | Arm and body | Runs two ROS action servers for scripted gestures and continuous head tracking. | Lenny Kossyk |
| [pkg_pib_bridge](packages/pkg_pib_bridge/README.md) | Arm and body | Connects speech, listening and named poses to [pib-backend](https://github.com/pib-rocks/pib-backend). | Lenny Kossyk |
| [pkg_face_ui](packages/pkg_face_ui/README.md) | Arm and body | Displays Georg’s eyes, yes/no prompts and a touch keyboard on the robot. | Unassigned |
| [pkg_sim](packages/pkg_sim/README.md) | Sim and evaluation | Replaces Georg’s hardware drivers so the same ROS stack runs in a simulated world. | Lenny Kossyk |
| [pkg_replay](packages/pkg_replay/README.md) | Sim and evaluation | Rebuilds a map from recorded sensors by running [SLAM](packages/pkg_replay/../pkg_slam/README.md) on the recording’s clock. | Lenny Kossyk |
| [pkg_eval](packages/pkg_eval/README.md) | Sim and evaluation | Compares agent tool calls across Ollama models and tests complete tasks in simulation. | Lenny Kossyk |
| [pkg_viz](packages/pkg_viz/README.md) | Tools | Shows live ROS data in Lichtblick or RViz and replays MCAP recordings in the browser. | Unassigned |
| [pkg_examples](packages/pkg_examples/README.md) | Tools | Shows how to choose a grasping hand from a topic and cancel a countdown action. | Lenny Kossyk |
| [pkg_interfaces](packages/pkg_interfaces/README.md) | Tools | Defines the ROS messages, services and actions shared by Georg’s packages. | Lenny Kossyk |
| docker_base_image | Tools | – | – |
<!-- overview:end -->

## Usage

**First run on a PC** · [System setup](system-files/README.md) requires Git and Docker. Run all commands from the repo root.

```bash
(cd system-files && bash setup-PC.sh)
cp -n .env.example .env
```

1. Set the world and cameras in [`.env`](.env.example). Without an NVIDIA GPU, choose `GEORG_CAMERA=engine`.
2. Run `./projectctl.bash build sim` once, then `./projectctl.bash up sim`. Open [Lichtblick](http://localhost:8080/lichtblick_start/) if the browser stays closed.
3. Pick `nav` for the map or `sim` for the camera. [All four layouts](packages/pkg_viz/README.md#run) · [3D viewer](http://localhost:8082) for worlds with a splat.
4. Stop the simulation with `./projectctl.bash down sim`.

<details>
<summary>Modes, logs and development commands</summary>

| Mode | Runs |
|---|---|
| `sim` | ROS stack with simulated hardware on the PC |
| `mock` | Task manager without the full stack |
| `replay` | Live SLAM on a [recording](packages/pkg_replay/README.md) |
| `real` | Robot hardware on the Jetson, requires `real` in `/etc/georg/mode` |

| What | Command |
|---|---|
| Start | `./projectctl.bash up sim` (or `real`, `mock`) |
| Is everything running? | `./projectctl.bash status` |
| Logs | `./projectctl.bash logs <container>`, e.g. `logs safety` |
| Change code without a rebuild | `./projectctl.bash watch sim` |
| Shell in a container | `docker exec -it <container> bash` |
| Pause / resume | `./projectctl.bash stop` / `./projectctl.bash start sim` |
| Shut everything down | `./projectctl.bash down` |

Use `./projectctl.bash help` for all commands.

</details>

### What Georg can do

| Capability | How | Package |
|---|---|---|
| Missions (XML) | `start_mission` with a file from [missions](packages/pkg_mission_runner/mission_runner/config/missions/) | [pkg_mission_runner](packages/pkg_mission_runner/README.md) |
| Free tasks via the language model | `set_mode agent`, then `instruct` | [pkg_task_manager](packages/pkg_task_manager/README.md) |
| Drive by joystick or goal | joystick, or a goal in Lichtblick | [pkg_drive](packages/pkg_drive/README.md), [pkg_nav2](packages/pkg_nav2/README.md) |
| Explore on its own | own compose call, see the package README | [pkg_explore](packages/pkg_explore/README.md) |
| Detect and remember objects | Select `GEORG_PERCEPTION=camera` for YOLO or `sim_coordinates` for world objects | [pkg_object_detection](packages/pkg_object_detection/README.md), [pkg_object_memory](packages/pkg_object_memory/README.md) |
| Speak, listen, gestures, arm | Speech actions, gestures, named poses or arm IK | [pkg_pib_bridge](packages/pkg_pib_bridge/README.md), [pkg_gestures](packages/pkg_gestures/README.md), [pkg_body_kinematics](packages/pkg_body_kinematics/README.md) |
| Play back a recording | `GEORG_REPLAY_BAG=<path> ./projectctl.bash up replay` | [pkg_replay](packages/pkg_replay/README.md) |
| Test the agent overnight | `packages/pkg_eval/night.bash` | [pkg_eval](packages/pkg_eval/README.md) |

- [Motion gate](packages/pkg_safety/README.md) · Nav2 needs enable and both heartbeats. Gated joint commands check enable only. The sim auto-approves enable.
- **Outside the gate** · joystick commands and legacy SDK gestures.

<details>
<summary>ROS commands for missions and the agent in simulation</summary>

In the sim, open the task manager with `docker exec -it task_manager /ros_entrypoint.sh bash`. Choose individual commands below.

```bash
ros2 service call /list_missions georg_task_manager_msgs/srv/ListMissions
ros2 service call /start_mission georg_task_manager_msgs/srv/StartMission "{mission_id: greeting}"
ros2 service call /cancel_mission georg_task_manager_msgs/srv/CancelMission
ros2 service call /task_manager/set_mode georg_task_manager_msgs/srv/SetMode "{mode: agent}"
ros2 service call /instruct georg_task_manager_msgs/srv/Instruct "{text: 'Drive to the table'}"
ros2 topic echo /mission_status georg_task_manager_msgs/msg/MissionStatus   # output from the first mission on
```

</details>

### Maintaining the packages

- [Base image](packages/docker_base_image/Dockerfile) · common ROS packages and [shared interface definitions](packages/pkg_interfaces/README.md).
- [Packages](packages/) · each container builds its own dependencies and code from this repo or a pinned upstream project.
- [README template](templates/README_template.md) · update the interface tables, then run `python3 scripts/update_overview.py`. [overview.yaml](scripts/overview.yaml) supplies groups and external links.
- Generate class diagrams with `python3 scripts/update_readme_diagram.py packages/pkg_examples/examples`, substituting the ROS package folder.

## IP addresses

<details>
<summary>Robot network · 192.168.2.0/24</summary>

- Use DNS names or full domains, for example `ping jetson` or `ping jetson.georg.net`.
- Hardware and containers use static addresses. Laptops use DHCP.

| IP range              | Use                                      | Type   |
|-----------------------|------------------------------------------|--------|
| 192.168.2.1–20    | Physical hardware                        | Static |
| 192.168.2.21–50   | pib-backend containers                   | Static |
| 192.168.2.51–80   | Containers on the Jetson                 | Static |
| 192.168.2.100–254 | External physical hardware (laptops)     | DHCP   |

| IP   | DNS                | Use                                               |
|------|--------------------|---------------------------------------------------|
| 192.168.2.2  | jetson             | Jetson Thor                                       |
| 192.168.2.20 | edu-motor-board    | EduArt Ethernet→CAN motor controller adapter      |
| 192.168.2.21 | pib-rosbridge      | rosbridge (ROS→HTTP) container                    |
| 192.168.2.22 | pib-flask          | Flask API container                               |
| 192.168.2.23 | pib-blockly        | Blockly server (block-based programming) container |
| 192.168.2.24 | pib-camera         | Luxonis camera node container                     |
| 192.168.2.25 | pib-motors         | servo motor control node container                |
| 192.168.2.26 | pib-webots         | Webots simulator container                        |
| 192.168.2.27 | pib-voiceassistant | voice assistant container                         |
| 192.168.2.28 | pib-ros-programs   | Cerebra programs container                        |
| 192.168.2.29 | pib-display        | display container                                 |
| 192.168.2.30 | pib-audio-io       | audio I/O container                               |
| 192.168.2.40 | pib-cerebra        | Cerebra web server container                      |

</details>
