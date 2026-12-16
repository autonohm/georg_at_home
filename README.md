# Georg Dahoam

Software für den AutonOhm 'Georg' roboter.

## Überblick

Alle Pakete und wie sie zusammenhängen: durchgezogen = Topic, gestrichelt = Service, Action oder
Aufruf. Erzeugt mit `python3 scripts/update_overview.py` aus den Paket-READMEs und
`scripts/overview.yaml` – nicht von Hand ändern.

<!-- overview:start -->
```mermaid
flowchart TB
    subgraph area_0["Fahren und Karte"]
        pkg_drive["drive"]
        pkg_slam["slam"]
        pkg_nav2["nav2"]
        pkg_explore["explore"]
        pkg_safety["safety"]
    end
    subgraph area_1["Wahrnehmung"]
        pkg_object_detection["object_detection"]
        pkg_object_memory["object_memory"]
    end
    subgraph area_2["Gehirn"]
        pkg_task_manager["task_manager"]
        pkg_mission_runner["mission_runner"]
    end
    subgraph area_3["Arm und Körper"]
        pkg_body_kinematics["body_kinematics"]
        pkg_pib_model["pib_model"]
        pkg_gestures["gestures"]
        pkg_pib_bridge["pib_bridge"]
        pkg_face_ui["face_ui"]
    end
    subgraph area_4["Sim und Auswertung"]
        pkg_sim["sim"]
        pkg_replay["replay"]
        pkg_eval["eval"]
    end
    subgraph area_5["Werkzeuge"]
        pkg_viz["viz"]
        pkg_examples["examples"]
        pkg_interfaces["interfaces"]
        docker_base_image["docker_base_image"]
    end
    subgraph outside["Außerhalb des Repos"]
        pib_backend[/"pib-backend (Raspi): Servos, OAK-D-Kamera, Audio"/]
        hardware[/"Hardware: Lidare, Motorsteuerung (CAN)"/]
        ollama[/"Ollama auf dem Host: LLM qwen3:8b"/]
    end
    pkg_body_kinematics -->|"global_costmap/footprint<br>local_costmap/footprint"| pkg_nav2
    pkg_body_kinematics -.->|"safety/apply_joint_trajectory"| pkg_safety
    pkg_drive -->|"cmd_vel"| pkg_sim
    pkg_drive -.->|"set_mode"| pkg_task_manager
    pkg_eval -.->|"perception/forget"| pkg_object_memory
    pkg_eval -->|"sim/set_world"| pkg_sim
    pkg_eval -.->|"instruct"| pkg_task_manager
    pkg_explore -.->|"navigate_to_pose"| pkg_nav2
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
    pkg_pib_model -->|"joint_states"| pkg_body_kinematics
    pkg_safety -.->|"apply_joint_trajectory"| pib_backend
    pkg_safety -->|"safety/velocity_lock"| pkg_drive
    pkg_safety -.->|"apply_joint_trajectory"| pkg_pib_model
    pkg_safety -->|"safety/motion_decisions"| pkg_task_manager
    pkg_sim -->|"merged_scan"| pkg_nav2
    pkg_sim -->|"chest_camera/depth/image_raw"| pkg_object_detection
    pkg_sim -->|"perception/detections"| pkg_object_memory
    pkg_sim -->|"merged_scan"| pkg_slam
    pkg_slam -->|"map"| pkg_explore
    pkg_slam -->|"map<br>odom/lidar"| pkg_nav2
    pkg_task_manager -.->|"pib_gestures_interface"| pkg_gestures
    pkg_task_manager -.->|"navigate_to_pose<br>spin"| pkg_nav2
    pkg_task_manager -.->|"perception/detect<br>perception/locate_object"| pkg_object_detection
    pkg_task_manager -.->|"perception/list_objects"| pkg_object_memory
    pkg_task_manager -.->|"audio/listen<br>speech/speak"| pkg_pib_bridge
    pkg_task_manager -->|"task_manager/heartbeat"| pkg_safety
    pkg_task_manager -.->|"perception/detect<br>perception/locate_object"| pkg_sim
    pkg_drive -.->|"Fahrbefehle (CAN)"| hardware
    hardware -.->|"Lidar-Scans"| pkg_slam
    pkg_pib_bridge -.->|"Sprache, Audio, Posen"| pib_backend
    pkg_gestures -.->|"Gesten (pib SDK)"| pib_backend
    pkg_object_detection -.->|"eigenes YOLO (Install-Skript)"| pib_backend
    pkg_task_manager -.->|"RAI-Agent"| ollama
```

| Paket | Bereich | Zweck | Owner |
|---|---|---|---|
| [pkg_drive](packages/pkg_drive/README.md) | Fahren und Karte | Drives Georg's wheels: joystick and Nav2 → `twist_mux` → `twist_limiter` → EduArt motor driver. Uses [edu_robot](https://github.com/EduArt-Robotik/edu_robot) and [edu_robot_control](https://github.com/EduArt-Robotik/edu_robot_control) (EduArt, pinned in the `Dockerfile`), `joy_linux` and `twist_mux`. | Lenny Kossyk |
| [pkg_slam](packages/pkg_slam/README.md) | Fahren und Karte | Simultaneous localisaton and mapping + lidar interface | – |
| [pkg_nav2](packages/pkg_nav2/README.md) | Fahren und Karte | Simultaneous localisaton and mapping + lidar interface | – |
| [pkg_explore](packages/pkg_explore/README.md) | Fahren und Karte | Autonomous exploration on Nav2: two frontier explorers (built from source, pinned), compared in the sim. | Lenny Kossyk |
| [pkg_safety](packages/pkg_safety/README.md) | Fahren und Karte | Motion gate: base and arms move only while the operator holds enable; refusals are reported. | Lenny Kossyk |
| [pkg_object_detection](packages/pkg_object_detection/README.md) | Wahrnehmung | Finds objects with our YOLO model (26 household classes) in the chest RGB-D camera and answers Georg's perception interfaces with their 3D positions in the map frame. Also holds the model (`Modell/`) and its install into the pib-backend camera on the OAK-D (`pib_backend/`). | Lenny Kossyk |
| [pkg_object_memory](packages/pkg_object_memory/README.md) | Wahrnehmung | Perception for the brain: remembers every object Georg has seen, in the map frame, and lists them on request. | Lenny Kossyk |
| [pkg_task_manager](packages/pkg_task_manager/README.md) | Gehirn | Starts XML missions on the mission runner, or lets the RAI agent call Georg's interfaces directly. | Lenny Kossyk |
| [pkg_mission_runner](packages/pkg_mission_runner/README.md) | Gehirn | Runs mounted BehaviorTree.CPP XML missions; its blocks call Georg's ROS interfaces directly. | Lenny Kossyk |
| [pkg_body_kinematics](packages/pkg_body_kinematics/README.md) | Arm und Körper | Tells whether pib's palm can reach a pose (and why not) and moves the palm there, with the inverse kinematics of the pib-sdk and pib's motor limits. In the sim the Nav2 footprint follows the arms. | Lenny Kossyk |
| [pkg_pib_model](packages/pkg_pib_model/README.md) | Arm und Körper | Publishes Georg's whole model: the base from [georg_description](https://github.com/autonohm/georg_description) (Sam, pinned in the `Dockerfile`) and the movable pib on it, plus fake motors for simulation. | Lenny Kossyk |
| [pkg_gestures](packages/pkg_gestures/README.md) | Arm und Körper | Gestures (point, greet, look at, hands) and face follow of pib as their own container; moved out of `pkg_task_manager`. | Lenny Kossyk |
| [pkg_pib_bridge](packages/pkg_pib_bridge/README.md) | Arm und Körper | Bridge between Georg's stack and [pib-backend](https://github.com/pib-rocks/pib-backend): speech, listening and – on the robot – named poses, with a fixed allowlist. | Lenny Kossyk |
| [pkg_face_ui](packages/pkg_face_ui/README.md) | Arm und Körper | Face display for Georg: draws the pib eyes and shows simple on-screen dialogs. | – |
| [pkg_sim](packages/pkg_sim/README.md) | Sim und Auswertung | Simulates Georg's mobile base, lidars, head camera and chest RGB-D camera in a polygon map, a MolmoSpaces house or an InteriorGS apartment; with a GPU the cameras can render a 3D Gaussian Splatting scene. Owner: Lenny Kossyk · Status: in progress | Lenny Kossyk |
| [pkg_replay](packages/pkg_replay/README.md) | Sim und Auswertung | Replays a recording without its SLAM output, so the live stack (SLAM) runs on it like on the robot. | Lenny Kossyk |
| [pkg_eval](packages/pkg_eval/README.md) | Sim und Auswertung | Evaluation rig: Georg's agent on rai_bench cases (fake world, several Ollama models) and on sim scenarios at night. | Lenny Kossyk |
| [pkg_viz](packages/pkg_viz/README.md) | Werkzeuge | Visualisation package (RVIZ + RQT) | – |
| [pkg_examples](packages/pkg_examples/README.md) | Werkzeuge | Reference package: one topic example and one cancellable action example, built after `AGENTS.md`. | Lenny Kossyk |
| [pkg_interfaces](packages/pkg_interfaces/README.md) | Werkzeuge | All `.msg`/`.srv`/`.action` of the project. Built into the base image (`packages/docker_base_image`), so every container has them. No container of its own (`PKG_IGNORE`). | Lenny Kossyk |
| docker_base_image | Werkzeuge | – | – |
<!-- overview:end -->

## Plan
Es kommt noch ein Setup-skript um die ganzen container parallel zu bauen, und ein weiteres um systemseitige Software am Hauptcomputer (Jetson Thor) einzustellen.  
Der Pi soll relativ wenig Software ausführen, bzw ein leicht modifiziertes [pib-backend](https://github.com/autonohm/pib-backend).

## docker_base_image
Dieser Ordner baut einen container der als Basis für alle Pakete verwendet wird.  
Darin enthalten sind standard-Pakete und Nachrichten-definitionen.

## packages
Dieser Ordner enthält die Bauanweisungen der einzelnen Subsysteme.  
Die Implementation dieser Sybsysteme kann direkt vorlegen, oder eine Referenz auf ein externes Github repo sein.  


Jedes Subsystem definiert einen eigenen Container, damit dependencies separat gehalten werden.  
Sowie einen `launch-content` Ordner der auf Laufzeit in den container verlinkt wird, und alles enthält was potentiell schnell geändert werden muss (ohne den container neu zu bauen). Z.b. Parameter und Launch files.  
Die Pakete eines Containers werden im Bauprozess kompiliert und ihre dependencies installiert.  
Der Plan ist den container nur bei Softwarerevisionen aktualisieren zu müssen, damit auf dem Roboter eine "production"-Version der Software laufen kann.

## IP Addressen
Es gibt einen DHCP server.  
Jedoch benötigen viele Teilnehmer statische Addressen.  

- Alle Addressen sind im Subnet `192.168.2.0/24` unterbracht.  
- Subsysteme können durch pingen überprüft werden.
- Alle IPs haben DNS resolving: Namen können verwendet werden.  
  (entweder nur mit Namen `ping jetson` oder mit voller Domain `ping jetson.georg.net`)

### Übersicht
| IP Bereich            | Verwendung                               | Typ    |
|-----------------------|------------------------------------------|--------|
| 192.168.2.1 - ".20    | Physikalische Hardware                   | Static |
| 192.168.2.21 - ".50   | Container auf dem Pib                    | Static |
| 192.168.2.51 - ".80   | Container auf dem Jetson                 | Static |
| 192.168.2.100 - ".255 | Externe physikalische Hardware (Laptops) | DHCP   |


### Detail
<details>

<summary>Vollständige Liste der IP addressen</summary>

| IP   | DNS                | Verwendung                                                     |
|------|--------------------|----------------------------------------------------------------|
| ".1  | raspi              | Raspi auf dem Pib                                              |
| ".2  | jetson             | Jetson thor                                                    |
| ".20 | edu-motor-board    | EduArt Ethernet→CAN Motorcontroller adapter                    |
| ".21 | pib-rosbridge      | rosbridge (ROS→HTTP) container am Pib                          |
| ".22 | pib-flask          | Flask API container am Pib                                     |
| ".23 | pib-blockly        | Blockly server (blockbasiertes Programmieren) container am Pib |
| ".24 | pib-camera         | Luxonis Kamera Node container am Pib                           |
| ".25 | pib-motors         | Servomotor Steuerung Node container am Pib                     |
| ".26 | pib-webots         | Webots Simulator container am Pib                              |
| ".27 | pib-voiceassistant | Voice assistant container am Pib                               |
| ".28 | pib-ros-programs   | Cerebra Programme container am Pib                             |
| ".29 | pib-display        | Display container am Pib                                       |
| ".30 | pib-audio-io       | Audio I/O container am Pib                                     |
| ".40 | pib-cerebra        | Cerebra Webserver container am Pib                             |

</details>
