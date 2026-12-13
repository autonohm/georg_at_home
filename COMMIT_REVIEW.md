# Georg · Gemeinsame Durchsicht

Jede Datei, die sich seit dem Start der Integration (`f94bc5d`, 05.12.) geändert hat, einmal im
Endstand lesen: `git diff -M f94bc5d..HEAD -- <datei>`. Abgehakt = gelesen und passt; Befunde
→ Liste in `PLAN.md`. Alte Commit-Liste: `git show 232ff2b:COMMIT_REVIEW.md`.

## An das Team

Was Lenny den Ownern schreibt – Beschlüsse und Hinweise aus der Durchsicht, je Owner.

Set mode problem lösen zwischen drive und taskmanager bzw. task_manager prefix
Andere Arena raus suchen und muss austauschbar sein.. Und im RAX style validator haben

### Sam (`pkg_drive`)

- **Vorschlag, noch nicht fest (Lenny dafür, spricht mit Sam; bis dahin bleibt alles):**
  `twist_limiter` (eigener C++-Knoten) raus, dafür Nav2 `velocity_smoother` einmal hinter
  `twist_mux` für alle Quellen. Heute glätten beide Nav2-Befehle doppelt mit verschiedenen Grenzen
  (0,4 m/s · 0,3 m/s² gegen 0,47 m/s · 0,2 m/s²). Sagt Sam nein, bauen wir einen Umweg.
- **Hinweis:** neue Sperre `task_manager` in `twist_mux` (Priorität 50, `5b6578f`) – ohne laufenden
  Taskmanager fährt Nav2 (Priorität 10) nicht, auch nicht mit Zielen aus RViz. Joystick geht immer.
- **Hinweis:** `twist_limiter` bremst schon nach 0,3 s ohne Befehl statt 2 s (`cb3bbd7`).
- **Geklärt (Treiber-Code):** `edu_robot` schaltet nach 1 s ohne Twist die Motoren aus. Seit
  `ed7f576` (03.12.) sendet `twist_limiter` durchgehend, und `twist_zero_unautorepeater` hält den
  ruhenden Joystick aus `twist_mux` heraus → Problem gelöst, am Roboter bestätigen. Der
  `unautorepeater` bleibt, bis es einen Ersatz gibt.
- **Beschlossen (Lenny, 13.12.):** neue Tastenbelegung (`2d03041`, am Logitech-Controller per USB
  ausprobiert) bleibt; Taste 7 ist doppelt belegt (`indicate_turn_right` und
  `override_collision_avoidance`) → wird aufgelöst.
- **Hinweis:** `twist_limiter` misst den Timeout mit `system_clock` statt der Node-Uhr; unter Last
  in der Sim bremst er dann ohne Grund. `edu_robot_control` ohne festen Commit geklont.

## Fremde Pakete

### pkg_drive · Owner Sam 'snaens' Pelz (package.xml) · 4 Dateien · +20/−5

- [x] M `Dockerfile` (13.12.: EduArt-Repos gepinnt)
- [x] M `README.md` (13.12.: auf Vorlage)
- [x] M `config/twist_limiter.yaml` +1/−0
- [x] M `config/twist_mux/twist_mux_locks.yaml` +6/−0
- [x] M `docker-compose.yaml` +8/−3
- [x] M `twist_limiter/src/main.cpp` +5/−2

### pkg_nav2 · Owner ? · 2 Dateien · +23/−50

- [ ] M `config/parameters/nav2_params.yaml` +15/−48
- [ ] M `docker-compose.yaml` +8/−2

### pkg_slam · Owner ? · 16 Dateien · +12520/−72

- [ ] M `config/parameters/slam_toolbox.yaml` +1/−1
- [ ] M `config/slam.launch.py` +28/−68
- [ ] M `docker-compose.yaml` +9/−3
- [ ] A `maps/Arena.yaml` +866/−0
- [ ] A `maps/Arena_AtHome.yaml` +4173/−0
- [ ] A `maps/Arena_AtHome_thor.yaml` +430/−0
- [ ] A `maps/Arena_visuals.xml` +400/−0
- [ ] A `maps/Molmo_val_10_s1.yaml` +2478/−0
- [ ] A `maps/Molmo_val_10_s2.yaml` +2470/−0
- [ ] A `maps/Wohnung.yaml` +581/−0
- [ ] A `maps/Wohnung_visuals.xml` +46/−0
- [ ] A `maps/arena_meshes/bottle.obj` +243/−0
- [ ] A `maps/arena_meshes/cup.obj` +243/−0
- [ ] A `maps/arena_meshes/cylinder.obj` +99/−0
- [ ] A `maps/arena_meshes/sphere.obj` +453/−0
- [ ] 1 Datei nur verschoben (R100): aus `pkg_task_manager` (1)

### pkg_face_ui · Owner Christoph Ruff (package.xml) · 1 Datei · +7/−2

- [ ] M `docker-compose.yaml` +7/−2

### pkg_urdf (seit 13.12. in pkg_pib_model) · Owner ? · 1 Datei · +7/−1

- [ ] M `docker-compose.yaml` +7/−1

### pkg_viz · Owner ? · 1 Datei · +8/−2

- [ ] M `docker-compose.yaml` +8/−2

### docker_base_image · Owner ? · 1 Datei · +8/−3

- [ ] M `Dockerfile` +8/−3

### pkg_object_detection · Owner ? · 2887 Dateien · +0/−4357

- [x] D `Datensatz/images` (1064 Dateien gelöscht) → YOLO-Datensatz raus aus git (`7739099`, Lenny)
- [x] D `Datensatz/labels` (1066 Dateien gelöscht) → YOLO-Datensatz raus aus git (`7739099`, Lenny)
- [x] D `Ergebnisse/Datensatz` (757 Dateien gelöscht) → YOLO-Datensatz raus aus git (`7739099`, Lenny)

## Umzüge

### pkg_gestures · Owner Lenny Kossyk · 66 Dateien · +167/−26

- [x] A `Dockerfile` +33/−0
- [x] A `README.md` +56/−0
- [x] A `config/gestures.launch.py` +27/−0
- [x] A `docker-compose.yaml` +45/−0
- [x] R `pib_facefollow_action/CMakeLists.txt` +0/−8 ← `packages/pkg_task_manager/pib_facefollow_action/CMakeLists.txt`
- [x] R `pib_facefollow_action/modules/pib_facefollow_client.py` +1/−1 ← `packages/pkg_task_manager/pib_facefollow_action/modules/pib_facefollow_client.py`
- [x] R `pib_facefollow_action/modules/pib_facefollow_server.py` +1/−1 ← `packages/pkg_task_manager/pib_facefollow_action/modules/pib_facefollow_server.py`
- [x] R `pib_facefollow_action/package.xml` +1/−3 ← `packages/pkg_task_manager/pib_facefollow_action/package.xml`
- [x] R `pib_gestures_action/CMakeLists.txt` +0/−8 ← `packages/pkg_task_manager/pib_gestures_action/CMakeLists.txt`
- [x] R `pib_gestures_action/modules/pib_gestures_client.py` +1/−1 ← `packages/pkg_task_manager/pib_gestures_action/modules/pib_gestures_client.py`
- [x] R `pib_gestures_action/modules/pib_gestures_server.py` +1/−1 ← `packages/pkg_task_manager/pib_gestures_action/modules/pib_gestures_server.py`
- [x] R `pib_gestures_action/package.xml` +1/−3 ← `packages/pkg_task_manager/pib_gestures_action/package.xml`
- [x] 54 Dateien nur verschoben (R100): aus `pkg_examples` (2), aus `pkg_task_manager` (52)

### pkg_task_manager · Owner Lenny (README sagt noch giu) · 232 Dateien · +5793/−11470

- [ ] M `Dockerfile` +2/−20
- [ ] M `README.md` +346/−314
- [ ] A `check_agent.bash` +56/−0
- [ ] A `check_agent.py` +183/−0
- [ ] A `check_capabilities.bash` +41/−0
- [ ] A `check_capabilities.py` +199/−0
- [ ] A `check_find.py` +121/−0
- [ ] A `check_missions.bash` +71/−0
- [ ] A `check_missions.py` +162/−0
- [ ] A `check_safety.bash` +79/−0
- [ ] A `check_safety.py` +145/−0
- [ ] M `config/task_manager.launch.py` +38/−73
- [ ] M `docker-compose.yaml` +15/−29
- [ ] A `georg_task_manager/config/params.yaml` +16/−0
- [ ] A `georg_task_manager/georg_task_manager/agent_mode.py` +157/−0
- [ ] A `georg_task_manager/georg_task_manager/agent_places.py` +94/−0
- [ ] A `georg_task_manager/georg_task_manager/agent_prompt.py` +54/−0
- [ ] A `georg_task_manager/georg_task_manager/agent_run.py` +127/−0
- [ ] A `georg_task_manager/georg_task_manager/agent_tools.py` +176/−0
- [ ] A `georg_task_manager/georg_task_manager/agent_tools_seeing.py` +97/−0
- [ ] A `georg_task_manager/georg_task_manager/georg.py` +117/−0
- [ ] M `georg_task_manager/georg_task_manager/interface.py` +18/−94
- [ ] M `georg_task_manager/georg_task_manager/main.py` +181/−130
- [ ] M `georg_task_manager/georg_task_manager/mission_selector.py` +48/−76
- [ ] A `georg_task_manager/georg_task_manager/missions/describe_scene.py` +20/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/describe_scene_georg.py` +23/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/dialog.py` +50/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/face_tracking.py` +45/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/greet_person.py` +16/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/greeting.py` +21/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/nav2_test.py` +82/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/party_reception.py` +85/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/priority_test.py` +33/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/reception.py` +86/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/safety_test.py` +26/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/start_task_manager.py` +18/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/test_dialog.py` +39/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/vision_off.py` +20/−0
- [ ] A `georg_task_manager/georg_task_manager/missions/vision_on.py` +25/−0
- [ ] M `georg_task_manager/georg_task_manager/task_manager.py` +83/−95
- [ ] M `georg_task_manager/georg_task_manager/tasks/base.py` +29/−4
- [ ] A `georg_task_manager/georg_task_manager/tasks/branch.py` +61/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/describe_scene.py` +60/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/detection.py` +97/−0
- [ ] R `georg_task_manager/georg_task_manager/tasks/face_follow.py` +7/−13 ← `packages/pkg_task_manager/georg_task_manager/georg_task_manager/tasks/FaceFollow.py`
- [ ] A `georg_task_manager/georg_task_manager/tasks/gesture.py` +83/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/gestures.py` +95/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/listen.py` +87/−0
- [ ] R `georg_task_manager/georg_task_manager/tasks/locate_object.py` +10/−10 ← `packages/pkg_task_manager/georg_task_manager/georg_task_manager/tasks/LocateObject.py`
- [ ] A `georg_task_manager/georg_task_manager/tasks/look_around.py` +51/−0
- [ ] M `georg_task_manager/georg_task_manager/tasks/nav2_go.py` +71/−58
- [ ] A `georg_task_manager/georg_task_manager/tasks/navigate_place.py` +181/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/navigate_pose.py` +78/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/perception.py` +176/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/remember.py` +37/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/scene_text.py` +179/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/speak.py` +90/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_agent_tasks.py` +50/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_gesture.py` +27/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_scene_text.py` +43/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_small_tasks.py` +67/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_speech_tasks.py` +34/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_timeout_watcher.py` +153/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/test_wait_for_pose.py` +38/−0
- [ ] M `georg_task_manager/georg_task_manager/tasks/timeout_watcher.py` +130/−61
- [ ] A `georg_task_manager/georg_task_manager/tasks/wait.py` +68/−0
- [ ] A `georg_task_manager/georg_task_manager/tasks/wait_for_pose.py` +49/−0
- [ ] A `georg_task_manager/georg_task_manager/test_agent.py` +170/−0
- [ ] A `georg_task_manager/georg_task_manager/test_mission_selector.py` +16/−0
- [ ] A `georg_task_manager/georg_task_manager/test_task_manager.py` +106/−0
- [ ] M `georg_task_manager/package.xml` +7/−8
- [ ] M `georg_task_manager/setup.py` +20/−18
- [ ] A `mission_watcher.py` +118/−0
- [ ] A `motion_samples.py` +90/−0
- [ ] D `georg_task_manager/README.md` (1 Datei gelöscht)
- [ ] D `georg_task_manager/georg_task_manager` (91 Dateien gelöscht)
- [ ] D `maps/README.md` (1 Datei gelöscht)
- [ ] D `pib-audio/README.md` (1 Datei gelöscht)
- [ ] D `pib-audio/requirements.lock.txt` (1 Datei gelöscht)
- [ ] D `pib-audio/requirements.txt` (1 Datei gelöscht)
- [ ] D `pib-audio/src` (25 Dateien gelöscht)
- [ ] D `pib_facefollow_action/LICENSE` (1 Datei gelöscht)
- [ ] D `pib_gestures_action/LICENSE` (1 Datei gelöscht)
- [ ] D `pkg_navigation/README.md` (1 Datei gelöscht)
- [ ] D `pkg_navigation/drive_route_server_pkg` (15 Dateien gelöscht)
- [ ] D `pkg_navigation/georg_nav_msgs` (2 Dateien gelöscht)
- [ ] D `pkg_navigation/navigate_server_pkg` (16 Dateien gelöscht)
- [ ] D `wiki/Create-a-New-Task.md` (1 Datei gelöscht)

### pkg_interfaces · Owner Lenny Kossyk · 39 Dateien · +387/−28

- [ ] A `README.md` +19/−0
- [ ] A `georg_arm_msgs/CMakeLists.txt` +16/−0
- [ ] A `georg_arm_msgs/action/MoveArm.action` +11/−0
- [ ] A `georg_arm_msgs/msg/Reach.msg` +11/−0
- [ ] R `georg_arm_msgs/package.xml` +5/−10 ← `packages/pkg_examples/pib_action_template/package.xml`
- [ ] A `georg_arm_msgs/srv/CheckReach.srv` +6/−0
- [ ] A `georg_examples_msgs/CMakeLists.txt` +13/−0
- [ ] A `georg_examples_msgs/action/Countdown.action` +6/−0
- [ ] A `georg_examples_msgs/package.xml` +21/−0
- [ ] R `georg_gesture_msgs/CMakeLists.txt` +5/−9 ← `packages/pkg_task_manager/pkg_navigation/georg_nav_msgs/CMakeLists.txt`
- [ ] A `georg_gesture_msgs/action/PibPose.action` +11/−0
- [ ] R `georg_gesture_msgs/package.xml` +5/−5 ← `packages/pkg_task_manager/pkg_navigation/georg_nav_msgs/package.xml`
- [ ] A `georg_perception_msgs/CMakeLists.txt` +16/−0
- [ ] A `georg_perception_msgs/action/LocateObject.action` +9/−0
- [ ] A `georg_perception_msgs/package.xml` +20/−0
- [ ] A `georg_perception_msgs/srv/Detect.srv` +5/−0
- [ ] A `georg_perception_msgs/srv/ListObjects.srv` +4/−0
- [ ] A `georg_safety_msgs/CMakeLists.txt` +16/−0
- [ ] A `georg_safety_msgs/msg/MotionDecision.msg` +7/−0
- [ ] A `georg_safety_msgs/package.xml` +22/−0
- [ ] A `georg_safety_msgs/srv/ConfirmMotion.srv` +7/−0
- [ ] A `georg_sim_msgs/CMakeLists.txt` +11/−0
- [ ] A `georg_sim_msgs/action/ResetSim.action` +11/−0
- [ ] A `georg_sim_msgs/package.xml` +18/−0
- [ ] A `georg_speech_msgs/CMakeLists.txt` +13/−0
- [ ] A `georg_speech_msgs/action/Speak.action` +13/−0
- [ ] R `georg_speech_msgs/package.xml` +4/−4 ← `packages/pkg_task_manager/pib-audio/src/datatypes/package.xml`
- [ ] A `georg_task_manager_msgs/CMakeLists.txt` +20/−0
- [ ] A `georg_task_manager_msgs/msg/MissionStatus.msg` +13/−0
- [ ] A `georg_task_manager_msgs/package.xml` +21/−0
- [ ] A `georg_task_manager_msgs/srv/CancelMission.srv` +5/−0
- [ ] A `georg_task_manager_msgs/srv/Instruct.srv` +7/−0
- [ ] A `georg_task_manager_msgs/srv/ListMissions.srv` +4/−0
- [ ] A `georg_task_manager_msgs/srv/SetMode.srv` +7/−0
- [ ] A `georg_task_manager_msgs/srv/StartMission.srv` +5/−0
- [ ] 4 Dateien nur verschoben (R100): aus `pkg_task_manager` (4)

## Eigene Pakete

### pkg_body_kinematics (bis 13.12. pkg_arm) · Owner Lenny Kossyk · 27 Dateien · +1636/−0

- [ ] A `Dockerfile` +44/−0
- [ ] A `README.md` +104/−0
- [ ] A `body_kinematics/body_kinematics/arm_node.py` +196/−0
- [ ] A `body_kinematics/body_kinematics/core.py` +154/−0
- [ ] A `body_kinematics/body_kinematics/core_footprint.py` +45/−0
- [ ] A `body_kinematics/body_kinematics/core_urdf.py` +59/−0
- [ ] A `body_kinematics/body_kinematics/footprint_node.py` +85/−0
- [ ] A `body_kinematics/body_kinematics/test_core.py` +75/−0
- [ ] A `body_kinematics/body_kinematics/test_core_footprint.py` +40/−0
- [ ] A `body_kinematics/body_kinematics/test_core_urdf.py` +24/−0
- [ ] A `body_kinematics/config/params.yaml` +22/−0
- [ ] A `body_kinematics/config/pib_arms.srdf` +10/−0
- [ ] A `body_kinematics/config/reach_map.yaml` +9/−0
- [ ] A `body_kinematics/launch/body_kinematics.launch.py` +45/−0
- [ ] A `body_kinematics/launch/reach_map.launch.py` +61/−0
- [ ] A `body_kinematics/package.xml` +30/−0
- [ ] A `body_kinematics/setup.cfg` +4/−0
- [ ] A `body_kinematics/setup.py` +30/−0
- [ ] A `check_arm.bash` +49/−0
- [ ] A `check_arm.py` +200/−0
- [ ] A `check_arm_targets.yaml` +17/−0
- [ ] A `check_drive_pose.bash` +60/−0
- [ ] A `check_drive_pose.py` +118/−0
- [ ] A `docker-compose.yaml` +31/−0
- [ ] A `render_arm.py` +124/−0
- [ ] 2 Dateien nur verschoben (R100): aus `pkg_examples` (2)

### pkg_object_detection (ROS-Teil, bis 13.12. pkg_camera_perception) · Owner Lenny Kossyk · 18 Dateien · +1080/−0

- [ ] A `Dockerfile` +46/−0
- [ ] A `README.md` +82/−0
- [ ] A `object_detection/object_detection/object_detection_node.py` +189/−0
- [ ] A `object_detection/object_detection/core.py` +66/−0
- [ ] A `object_detection/object_detection/core_eval.py` +154/−0
- [ ] A `object_detection/object_detection/test_core.py` +23/−0
- [ ] A `object_detection/object_detection/test_core_eval.py` +59/−0
- [ ] A `object_detection/config/params.yaml` +18/−0
- [ ] A `object_detection/config/yolo.yaml` +42/−0
- [ ] A `object_detection/launch/object_detection.launch.py` +61/−0
- [ ] A `object_detection/package.xml` +26/−0
- [ ] A `object_detection/setup.cfg` +4/−0
- [ ] A `object_detection/setup.py` +29/−0
- [ ] A `check_object_detection.bash` +50/−0
- [ ] A `check_object_detection.py` +200/−0
- [ ] A `docker-compose.yaml` +31/−0
- [ ] 2 Dateien nur verschoben (R100): aus `pkg_task_manager` (2)

### pkg_eval · Owner Lenny Kossyk · 20 Dateien · +1329/−0

- [ ] A `Dockerfile` +40/−0
- [ ] A `README.md` +121/−0
- [ ] A `docker-compose.yaml` +41/−0
- [ ] A `evaluation/config/bench_cases.yaml` +86/−0
- [ ] A `evaluation/config/params.yaml` +6/−0
- [ ] A `evaluation/config/scenarios.yaml` +30/−0
- [ ] A `evaluation/evaluation/bench_run.py` +71/−0
- [ ] A `evaluation/evaluation/bench_tasks.py` +189/−0
- [ ] A `evaluation/evaluation/core.py` +155/−0
- [ ] A `evaluation/evaluation/core_scenario.py` +153/−0
- [ ] A `evaluation/evaluation/test_bench_tasks.py` +66/−0
- [ ] A `evaluation/evaluation/test_core.py` +57/−0
- [ ] A `evaluation/evaluation/test_core_scenario.py` +64/−0
- [ ] A `evaluation/package.xml` +19/−0
- [ ] A `evaluation/setup.cfg` +4/−0
- [ ] A `evaluation/setup.py` +24/−0
- [ ] A `night.bash` +50/−0
- [ ] A `scenario_run.py` +153/−0
- [ ] 2 Dateien nur verschoben (R100): aus `pkg_task_manager` (2)

### pkg_examples · Owner Lenny Kossyk · 33 Dateien · +642/−991

- [ ] M `Dockerfile` +6/−12
- [ ] M `README.md` +73/−11
- [ ] A `check_container.bash` +57/−0
- [ ] M `docker-compose.yaml` +8/−6
- [ ] A `examples/config/params.yaml` +13/−0
- [ ] A `examples/examples/core.py` +75/−0
- [ ] A `examples/examples/countdown_client_node.py` +100/−0
- [ ] A `examples/examples/countdown_server_node.py` +96/−0
- [ ] A `examples/examples/grasp_hand_selector_node.py` +52/−0
- [ ] A `examples/examples/spin.py` +25/−0
- [ ] A `examples/examples/test_core.py` +45/−0
- [ ] A `examples/launch/examples.launch.py` +33/−0
- [ ] A `examples/package.xml` +24/−0
- [ ] A `examples/setup.cfg` +4/−0
- [ ] A `examples/setup.py` +31/−0
- [ ] 2 Dateien nur verschoben (R100): aus `pkg_task_manager` (2)
- [ ] D `config/examples.launch.py` (1 Datei gelöscht)
- [ ] D `pib_action_template/CMakeLists.txt` (1 Datei gelöscht)
- [ ] D `pib_action_template/README_demo.md` (1 Datei gelöscht)
- [ ] D `pib_action_template/README_template.md` (1 Datei gelöscht)
- [ ] D `pib_action_template/action` (1 Datei gelöscht)
- [ ] D `pib_action_template/modules` (4 Dateien gelöscht)
- [ ] D `pib_topic_template/README.md` (1 Datei gelöscht)
- [ ] D `pib_topic_template/modules` (3 Dateien gelöscht)
- [ ] D `pib_topic_template/package.xml` (1 Datei gelöscht)
- [ ] D `pib_topic_template/setup.cfg` (1 Datei gelöscht)
- [ ] D `pib_topic_template/setup.py` (1 Datei gelöscht)

### pkg_explore · Owner Lenny Kossyk · 9 Dateien · +543/−0

- [ ] A `Dockerfile` +32/−0
- [ ] A `README.md` +47/−0
- [ ] A `check_explore.bash` +65/−0
- [ ] A `check_explore.py` +191/−0
- [ ] A `config/explore_lite.yaml` +11/−0
- [ ] A `config/frontier.yaml` +11/−0
- [ ] A `core.py` +111/−0
- [ ] A `docker-compose.yaml` +46/−0
- [ ] A `test_core.py` +29/−0

### pkg_object_memory (bis 13.12. pkg_perception) · Owner Lenny Kossyk · 13 Dateien · +464/−0

- [ ] A `Dockerfile` +20/−0
- [ ] A `README.md` +69/−0
- [ ] A `docker-compose.yaml` +27/−0
- [ ] A `object_memory/config/params.yaml` +4/−0
- [ ] A `object_memory/launch/object_memory.launch.py` +34/−0
- [ ] A `object_memory/package.xml` +25/−0
- [ ] A `object_memory/object_memory/core.py` +95/−0
- [ ] A `object_memory/object_memory/object_memory_node.py` +128/−0
- [ ] A `object_memory/object_memory/test_core.py` +33/−0
- [ ] A `object_memory/setup.cfg` +4/−0
- [ ] A `object_memory/setup.py` +25/−0
- [ ] 2 Dateien nur verschoben (R100): aus `pkg_task_manager` (2)

### pkg_pib_bridge · Owner Lenny Kossyk · 16 Dateien · +938/−0

- [ ] A `Dockerfile` +20/−0
- [ ] A `README.md` +102/−0
- [ ] A `docker-compose.yaml` +35/−0
- [ ] A `pib_bridge/config/params.yaml` +15/−0
- [ ] A `pib_bridge/launch/pib_bridge.launch.py` +43/−0
- [ ] A `pib_bridge/package.xml` +26/−0
- [ ] A `pib_bridge/pib_bridge/backend.py` +149/−0
- [ ] A `pib_bridge/pib_bridge/bridge_node.py` +178/−0
- [ ] A `pib_bridge/pib_bridge/core.py` +78/−0
- [ ] A `pib_bridge/pib_bridge/pose_server.py` +154/−0
- [ ] A `pib_bridge/pib_bridge/speech.py` +74/−0
- [ ] A `pib_bridge/pib_bridge/test_core.py` +35/−0
- [ ] A `pib_bridge/resource/pib_bridge` +0/−0
- [ ] A `pib_bridge/setup.cfg` +4/−0
- [ ] A `pib_bridge/setup.py` +25/−0
- [ ] 1 Datei nur verschoben (R100): aus `pkg_task_manager` (1)

### pkg_pib_model · Owner Lenny Kossyk · 21 Dateien · +1302/−0

- [ ] A `Dockerfile` +30/−0
- [ ] A `README.md` +90/−0
- [ ] A `docker-compose.yaml` +29/−0
- [ ] A `pib_model/.gitignore` +1/−0
- [ ] A `pib_model/config/params.yaml` +19/−0
- [ ] A `pib_model/config/pib_limits.yaml` +10/−0
- [ ] A `pib_model/config/pib_poses.yaml` +84/−0
- [ ] A `pib_model/launch/pib_model.launch.py` +47/−0
- [ ] A `pib_model/package.xml` +29/−0
- [ ] A `pib_model/pib_model/__init__.py` +0/−0
- [ ] A `pib_model/pib_model/convert.py` +159/−0
- [ ] A `pib_model/pib_model/description.py` +63/−0
- [ ] A `pib_model/pib_model/fake_motors_node.py` +152/−0
- [ ] A `pib_model/pib_model/mapping.py` +103/−0
- [ ] A `pib_model/pib_model/mesh_geometry.py` +137/−0
- [ ] A `pib_model/pib_model/model_node.py` +121/−0
- [ ] A `pib_model/pib_model/spin.py` +23/−0
- [ ] A `pib_model/pib_model/test_core.py` +152/−0
- [ ] A `pib_model/resource/pib_model` +0/−0
- [ ] A `pib_model/setup.cfg` +4/−0
- [ ] A `pib_model/setup.py` +49/−0

### pkg_replay · Owner Lenny Kossyk · 14 Dateien · +513/−0

- [ ] A `Dockerfile` +20/−0
- [ ] A `README.md` +47/−0
- [ ] A `check_replay.bash` +43/−0
- [ ] A `check_replay.py` +142/−0
- [ ] A `docker-compose.yaml` +35/−0
- [ ] A `replay/config/params.yaml` +13/−0
- [ ] A `replay/package.xml` +23/−0
- [ ] A `replay/replay/__init__.py` +0/−0
- [ ] A `replay/replay/core.py` +42/−0
- [ ] A `replay/replay/raw_only.py` +93/−0
- [ ] A `replay/replay/test_core.py` +27/−0
- [ ] A `replay/resource/replay` +0/−0
- [ ] A `replay/setup.cfg` +4/−0
- [ ] A `replay/setup.py` +24/−0

### pkg_safety · Owner Lenny Kossyk · 13 Dateien · +328/−0

- [ ] A `Dockerfile` +20/−0
- [ ] A `README.md` +52/−0
- [ ] A `docker-compose.yaml` +27/−0
- [ ] A `safety/config/params.yaml` +4/−0
- [ ] A `safety/launch/safety.launch.py` +34/−0
- [ ] A `safety/package.xml` +21/−0
- [ ] A `safety/resource/safety` +0/−0
- [ ] A `safety/safety/__init__.py` +0/−0
- [ ] A `safety/safety/core.py` +39/−0
- [ ] A `safety/safety/motion_gate_node.py` +76/−0
- [ ] A `safety/safety/test_core.py` +26/−0
- [ ] A `safety/setup.cfg` +4/−0
- [ ] A `safety/setup.py` +25/−0

### pkg_sim · Owner Lenny Kossyk · 56 Dateien · +4534/−0

- [ ] A `Dockerfile` +20/−0
- [ ] A `README.md` +235/−0
- [ ] A `check_arena.bash` +56/−0
- [ ] A `check_arena_views.py` +63/−0
- [ ] A `check_cameras.py` +139/−0
- [ ] A `check_molmo.bash` +54/−0
- [ ] A `check_tour.bash` +39/−0
- [ ] A `check_tour.py` +158/−0
- [ ] A `docker-compose.yaml` +31/−0
- [ ] A `georg_sim/config/arena_furniture.yaml` +44/−0
- [ ] A `georg_sim/config/params.yaml` +67/−0
- [ ] A `georg_sim/georg_sim/__init__.py` +1/−0
- [ ] A `georg_sim/georg_sim/arena.py` +143/−0
- [ ] A `georg_sim/georg_sim/arena_world.py` +178/−0
- [ ] A `georg_sim/georg_sim/camera_msgs.py` +107/−0
- [ ] A `georg_sim/georg_sim/camera_node.py` +197/−0
- [ ] A `georg_sim/georg_sim/camera_scene.py` +148/−0
- [ ] A `georg_sim/georg_sim/core.py` +128/−0
- [ ] A `georg_sim/georg_sim/fake_pib_backend_node.py` +79/−0
- [ ] A `georg_sim/georg_sim/footprint.py` +122/−0
- [ ] A `georg_sim/georg_sim/lidar.py` +112/−0
- [ ] A `georg_sim/georg_sim/map_yaml.py` +35/−0
- [ ] A `georg_sim/georg_sim/mjcf.py` +85/−0
- [ ] A `georg_sim/georg_sim/molmo.py` +198/−0
- [ ] A `georg_sim/georg_sim/molmo_world.py` +170/−0
- [ ] A `georg_sim/georg_sim/mujoco_base.py` +101/−0
- [ ] A `georg_sim/georg_sim/odometry.py` +92/−0
- [ ] A `georg_sim/georg_sim/perception.py` +86/−0
- [ ] A `georg_sim/georg_sim/perception_node.py` +183/−0
- [ ] A `georg_sim/georg_sim/reach.py` +54/−0
- [ ] A `georg_sim/georg_sim/scene_vertices.py` +44/−0
- [ ] A `georg_sim/georg_sim/shards.py` +63/−0
- [ ] A `georg_sim/georg_sim/sim2d_node.py` +176/−0
- [ ] A `georg_sim/georg_sim/simmj_node.py` +26/−0
- [ ] A `georg_sim/georg_sim/test_arena.py` +81/−0
- [ ] A `georg_sim/georg_sim/test_camera_msgs.py` +35/−0
- [ ] A `georg_sim/georg_sim/test_camera_scene.py` +56/−0
- [ ] A `georg_sim/georg_sim/test_core.py` +36/−0
- [ ] A `georg_sim/georg_sim/test_footprint.py` +48/−0
- [ ] A `georg_sim/georg_sim/test_map_yaml.py` +28/−0
- [ ] A `georg_sim/georg_sim/test_mjcf.py` +73/−0
- [ ] A `georg_sim/georg_sim/test_molmo.py` +110/−0
- [ ] A `georg_sim/georg_sim/test_perception.py` +59/−0
- [ ] A `georg_sim/georg_sim/test_reach.py` +12/−0
- [ ] A `georg_sim/georg_sim/test_scene_vertices.py` +32/−0
- [ ] A `georg_sim/georg_sim/test_shards.py` +43/−0
- [ ] A `georg_sim/georg_sim/test_world.py` +46/−0
- [ ] A `georg_sim/georg_sim/test_worlds.py` +33/−0
- [ ] A `georg_sim/georg_sim/world.py` +165/−0
- [ ] A `georg_sim/georg_sim/worlds.py` +95/−0
- [ ] A `georg_sim/launch/georg_sim.launch.py` +61/−0
- [ ] A `georg_sim/package.xml` +34/−0
- [ ] A `georg_sim/resource/georg_sim` +0/−0
- [ ] A `georg_sim/setup.cfg` +4/−0
- [ ] A `georg_sim/setup.py` +35/−0
- [ ] A `nav2_up.bash` +14/−0

## Repo

### (Wurzel) · 15 Dateien · +1581/−75

- [ ] A `.claude/settings.json` +15/−0
- [ ] A `.codex/hooks.json` +15/−0
- [ ] A `.env.example` +12/−0
- [ ] M `.gitignore` +13/−4
- [ ] A `.pre-commit-config.yaml` +44/−0
- [ ] A `.pylintrc` +54/−0
- [ ] A `AGENTS.md` +304/−0
- [ ] A `CLAUDE.md` +1/−0
- [ ] A `COMMIT_REVIEW.md` +339/−0
- [ ] A `FAQ.md` +162/−0
- [ ] A `REVIEW.md` +458/−0
- [ ] A `compose.real.yaml` +9/−0
- [ ] A `compose.yaml` +21/−0
- [ ] M `projectctl.bash` +125/−71
- [ ] A `ruff.toml` +9/−0

### scripts · 3 Dateien · +228/−0

- [ ] A `agent_quality_gate.py` +106/−0
- [ ] A `check_readme.py` +57/−0
- [ ] A `update_readme_diagram.py` +65/−0

### templates · 4 Dateien · +179/−0

- [ ] A `README_template.md` +39/−0
- [ ] A `core_template.py` +49/−0
- [ ] A `node_template.py` +60/−0
- [ ] A `test_core_template.py` +31/−0
