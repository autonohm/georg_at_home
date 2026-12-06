# Inventory (P0)

What exists on `integrate/pib-backend` at `f94bc5d` (2026-12-05), and where each piece goes in the
layer model of [PLAN.md](PLAN.md). No code was changed for this inventory.

Layers: **L0** interfaces (`pkg_interfaces`) · **L1** capabilities · **L2** sim (`pkg_sim`) ·
**L3** brain (`pkg_task_manager`) · **L4** safety (`pkg_safety`) · **L5** eval (`pkg_eval`).

## 1. Packages on the base commit

| Package | Started by `projectctl` | Content | Target |
| --- | --- | --- | --- |
| `docker_base_image` | build only | `ros:jazzy` + `georg_interfaces` (git clone, unpinned) + pib-backend `datatypes` (`PIB_BACKEND_REF=main`) | base image; pin both refs (P3) |
| `pkg_drive` | yes | edu_robot driver, `twist_mux`, `twist_limiter`, `twist_zero_unautorepeater`, `sim_mode` launch arg | L1 (unchanged); twist_mux gets the heartbeat lock (P1) |
| `pkg_slam` | yes | lidars, laser merger, rf2o, slam_toolbox, `sim_mode` | L1 (unchanged); maps move to `pkg_slam/maps` (P2) |
| `pkg_nav2` | yes | `nav2_bringup bringup_launch.py` (AMCL + map_server) | L1, replaced by `origin/pkg_nav2` (P1) |
| `pkg_urdf` | yes | `georg_description` (URDF, TF) | L1 (unchanged) |
| `pkg_face_ui` | yes | face display (`pib_ui_rs`, needs X11) | L1, not started in `sim` (no display needed) |
| `pkg_viz` | yes | RViz (needs `runtime: nvidia`, X11) | tooling, optional profile |
| `pkg_task_manager` | **no** (`SKIP_PACKAGES`) | `georg_task_manager`, `pib_gestures_action`, `pib_facefollow_action`, `pib-audio`, `pib_sdk_service`, `pib_sdk_shim`, `pkg_navigation` | split, see §2–§5 |
| `pkg_object_detection` | no (`SKIP_PACKAGES`) | YOLO dataset (~2900 files), model, pib-backend install script | stays; model is used through pib-backend (P6) |
| `pkg_examples` | no (`SKIP_PACKAGES`) | action/topic templates | stays |
| `pkg_speech` | no (`PKG_IGNORE`) | README only | stays ignored |

`projectctl.bash` on the base commit has **no profiles**: `up` starts every non-skipped package
with `sim_mode` from the caller's `GEORG_SIM_MODE` (default `false`), on two networks
(`pib-network` and the task manager's external `georg_pib-network`), with the default
`ROS_DOMAIN_ID` (0).

## 2. Task manager core (`georg_task_manager/georg_task_manager/`)

| File | What it does | Target |
| --- | --- | --- |
| `main.py` | ROS node; starts one mission 0.5 s after start in a thread with `asyncio.run`; Ctrl+C → `request_abort`, joins 5 s; rclpy signal handler off. SIGTERM is **not** handled (P1). | L3 `missions` mode |
| `mission_selector.py` | mission by number from env `MISSION_ID` or `input()` (numbers 1–11, 0 = exit) | L3: string IDs + start/cancel services (P4) |
| `task_manager.py` | sequential queue; `If` inserts its branch; priority retry rules (`_handle_failure`); publishes `task/current_task` | L3, kept as the `missions` engine (P4) |
| `Georg.py` | all ROS clients (§4), TF `map → base_footprint` → `state.map_pose` every 0.2 s, `odom` → `state.current_position`. `greet_action_client` is created **twice**. | L3 robot facade; clients become thin L0 wrappers |
| `interface.py` | `RobotState` dataclass (many unused flags) | L3 |
| `tasks/priority.py` | LOW 0 / MID 1 / HIGH 3 / CRITICAL 3 retries | L3 |
| `tasks/timeout_watcher.py` | `wait_for_action_result` (no resend on lost goal response, cancel waits forever), `wait_for_service_result`, `as_asyncio_future` | L3; fix in P1 |
| `tasks/nav2_go.py` | send `NavigateToPose`, resend if goal response is lost, cancel with 2 s timeout | L3 (pattern for all actions, P1) |

## 3. Tasks

Interface column: what the task calls today. Target: where the capability lives afterwards
(the task itself stays a thin L3 wrapper around the L0 action).

| Task | Interface today | Used by mission | Target capability | Notes |
| --- | --- | --- | --- | --- |
| `If(cond, then, otherwise)` | – (state) | Nav2_Test, PartyReception, FaceTracking | L3 control flow | keep |
| `Wait(t, priority)` | – (sleep, abortable) | Nav2_Test, PartyReception, FaceTracking | L3 control flow | `Wait(3.0)` for TF → replace by "wait for `map_pose`" (P1) |
| `Remember(func)` | – (state) | Greeting, Nav2_Test, PartyReception, FaceTracking | L3 control flow | keep |
| `ReturnToIdle` | – (state reset) | most | L3 | keep |
| `Speak(text)` | service `/play_audio_from_speech` (`datatypes/srv/PlayAudioFromSpeech`) | all speaking missions | L0 action `Speak` → L1 `pkg_pib_bridge` (real), text echo (sim) | text may be a function of state |
| `Listen()` | action `/record_audio` (`datatypes/action/RecordAudio`) | Greeting, Nav2_Test, PartyReception, FaceTracking | L0 action `Listen` → L1 `pkg_pib_bridge` (real), scripted answers (sim) | sets `state.last_heard_text`; `extract_name` helper |
| `Listening(sound)` | `Listen` action (import commented out → **NameError**) | DescribeScene (import only), Test_Mapping (commented) | L0 `Listen` (doorbell mode) | dead code, replaced by `Listen` |
| `NavigatePose(x, y, yaw)` | action `navigate_to_pose` (`nav2_msgs/NavigateToPose`) via `nav2_go` | Nav2_Test, PartyReception | L1 `pkg_nav2` | values may be functions of state |
| `NavigateObject(name, map)` | actions `nav/navigate_object_x` (`georg_nav_msgs/Navigate`) + `nav/drive_route` (`DriveRoute`) | Test_Mapping (disabled) | L1 `pkg_nav2` (place lookup → `navigate_to_pose`, as on Burr) | old A* stack, not in the image |
| `NavigateRoom(room, map)` | action `nav/navigate_room_x` (`Navigate`), imports `navigate_server` | none | L1 `pkg_nav2` | no position source (always fails) |
| `Gesture(mode, vx, vy, vz)` | action `pib_gestures_interface` (`PibGesturesInterface`) | Test_Mapping | L1 `pkg_gestures` | sets goal fields `gesture`, `camera_vector`, `pib_gesture="wave"` that do not match the action → **broken** |
| `GestureGreetPerson` (`tasks/GreetPerson.py`) | `pib_gestures_interface`, `pib_gesture=greet_person` | GreetPerson, PartyReception, FaceTracking | L1 `pkg_gestures` | |
| `GestureLookAt` | same, `look_at` | PartyReception, FaceTracking | L1 `pkg_gestures` | |
| `GesturePointTo` | same, `point_to` | PartyReception | L1 `pkg_gestures` | |
| `GestureGoRest` | same, `go_rest` | PartyReception, FaceTracking | L1 `pkg_gestures` | |
| `GestureOfferHand` (hand) | same, `offer_hand` | PartyReception, FaceTracking | L1 `pkg_gestures` | |
| `GestureOpenHand` (hand) | same, `open_hand` | PartyReception, FaceTracking | L1 `pkg_gestures` | |
| `GestureCloseHand` (hand) | same, `close_hand` | PartyReception, FaceTracking | L1 `pkg_gestures` | |
| `GestureOfferCloseHand` (hand) | same, offer + close | none | L1 `pkg_gestures` | |
| `GestureLocateObject` (`tasks/LocateObject.py`) | same, `locate_object` | none | L0 `LocateObject` → L1 `pkg_perception` + `pkg_gestures` | today a gesture, not a lookup |
| `FaceFollow` | action `pib_facefollow_interface` (`PibFaceFollowInterface`) | commented out in PartyReception/FaceTracking | L1 `pkg_gestures` | server offers `face_follow_interface` (name **mismatch**) and is not started by the launch file |
| `StartFaceTracking` / `StopFaceTracking` (vision) | services `/start_model`, `/stop_model` (`datatypes/srv`), model `face_detection_yunet_160x120` | StartObjectFaceDetection, StopObjectFaceDetection, FaceTracking | L1 `pkg_perception` (real: pib-backend camera) | |
| `StartObjectDetection` / `StopObjectDetection` (vision) | same services, model `yolov6n_coco_640x640` or `georg_yolov8n_26` | Vision on/off, DescribeSceneGeorg, FaceTracking | L1 `pkg_perception` | |
| `DescribeScene` (vision) | topic `/detections/<model>` (`datatypes/msg/DetectionArray`), 1.5 s | DescribeScene, DescribeSceneGeorg | L0 `Detect` → L1 `pkg_perception`; sentence building stays L3 | writes `state.scene_description` |

## 4. ROS interfaces used by the task manager

| Name | Kind | Type | Provider today | Target (L0 / L1) |
| --- | --- | --- | --- | --- |
| `/play_audio_from_speech` | service | `datatypes/srv/PlayAudioFromSpeech` | pib-backend voice assistant | `Speak` action (`pkg_interfaces`), `pkg_pib_bridge` |
| `/record_audio` | action | `datatypes/action/RecordAudio` | pib-backend | `Listen` action, `pkg_pib_bridge` |
| `audio/say` | topic pub | `std_msgs/String` | (nobody subscribes) | remove |
| `pib_gestures_interface` | action | `pib_gestures_action/PibGesturesInterface` | `pib_gestures_server.py` (task manager container) | `pkg_interfaces` `georg_gesture_msgs`, `pkg_gestures` |
| `pib_facefollow_interface` | action | `pib_facefollow_action/PibFaceFollowInterface` | not running (server name differs) | `pkg_interfaces`, `pkg_gestures` |
| `navigate_to_pose` | action | `nav2_msgs/NavigateToPose` | `pkg_nav2` | standard Nav2 type stays; place lookup in L3 |
| `nav/navigate_room_x`, `nav/navigate_object_x`, `nav/drive_route` | action | `georg_nav_msgs/Navigate`, `DriveRoute` | old `pkg_navigation` (not started) | remove after Nav2 runs (P4) |
| `/start_model`, `/stop_model` | service | `datatypes/srv/StartModel`, `StopModel` | pib-backend camera | `pkg_perception` (real) |
| `/detections/<model_id>` | topic sub | `datatypes/msg/DetectionArray` | pib-backend camera | `Detect` action, `pkg_perception` |
| `odom` | topic sub | `nav_msgs/Odometry` | `pkg_slam` (rf2o) / sim | position via TF `map → base_footprint` only (P1) |
| TF `map → base_footprint` | tf | – | slam_toolbox | `state.map_pose` (single position source, P1) |
| `task/current_task` | topic pub | `std_msgs/String` | task manager | keep; add mission status + heartbeat (P1) |

Message packages: `datatypes` (pib-backend, built in the base image), `georg_nav_msgs`,
`georg_msgs` (from `georg_interfaces`, cloned unpinned in the base image),
`pib_gestures_action`, `pib_facefollow_action` (in the task manager folder),
`pib-audio/src/datatypes` (a **second** package named `datatypes`, not built – would clash with pib-backend's).

## 5. Missions

| ID today | Mission | Tasks used | Target |
| --- | --- | --- | --- |
| 1 | `StartTaskManager` | Speak, ReturnToIdle | drop (smoke test only) |
| 2 | `Test_Mapping` | returns `0` (broken) | drop |
| 3 | `Greeting` | Speak, Listen, Remember | **port** (P4) `greeting` |
| 4 / 5 | `StartObjectFaceDetection` / `StopObjectFaceDetection` | Start/Stop vision | fold into perception (P6) |
| 6 | `GreetPerson` | GestureGreetPerson | merge into `greeting` |
| 7 | `PartyReception` | Wait, Speak, Listen, Remember, If, gestures (hand), NavigatePose | **port** (P4) `party_reception` |
| 8 | `FaceTracking` | vision, gestures, Speak, Listen, If (condition `find("yes") is not None` is always true) | **port** (P4) `face_tracking`, fix condition |
| 9 | `Nav2_Test` | Wait, Remember, If, Speak, Listen, NavigatePose | **port** (P4) `nav2_test` |
| 10 | `DescribeScene` | DescribeScene, Speak | **port** (P4) `describe_scene` |
| 11 | `DescribeSceneGeorg` | Start/StopObjectDetection, DescribeScene | variant of `describe_scene` (model parameter) |

## 6. Legacy code (to remove after replacement, P4)

- nested old copy `georg_task_manager/georg_task_manager/georg_task_manager/` (22 files)
- `bt/`, `tasks_bt/` (py_trees variant; `task_manager_bt` is still started by the launch file)
- 34 tracked `__pycache__` files
- second `greet_action_client` in `Georg.py`
- `pkg_navigation` (own A*, route driver) once Nav2 is the only navigation
- `pib-audio` (copy of the voice assistant; the real one runs in pib-backend)
- `maps/Nav_Test.yaml` in the task manager (moves to `pkg_slam/maps`)

## 7. Templates from `origin/pkg_task_manager_burr`

Taken over (move first, adapt in a separate commit):

| What | From | Phase | Note |
| --- | --- | --- | --- |
| `projectctl.bash` profiles `mock`/`sim`/`real`, root `compose.yaml`, domain per profile | root | P2 | `real` refused unless `/etc/georg/mode` is `real` |
| `pkg_sim` (`sim2d`, `simmj`, `sim_camera`, worlds, tools) | `packages/pkg_sim` | P2 | headless; `sim/ground_truth`, `sim/reset`, `/sim/set_world` |
| `georg_sim_msgs` (`ResetSim`) | `packages/pkg_interfaces` | P2 | |
| `pkg_pib_model` (pib URDF, fake motors, named poses, limits) | `packages/pkg_pib_model` | P2/P3 | gestures in sim |
| worlds `Nav_Test`, `Arena`, `Wohnung` (+ visuals, meshes) | `packages/pkg_slam/maps` | P2 | `Arena_AtHome` needs the USD (not in git) |
| `pkg_nav2` own launch file + MPPI Omni params | `origin/pkg_nav2` (Sam) and Burr | P1 | no AMCL, no map_server |
| `pkg_interfaces` layout (`georg_gesture_msgs`, `georg_speech_msgs`, `georg_task_manager_msgs`) | `packages/pkg_interfaces` | P3 | `Speak`/`Listen` renamed from `Say`/`Listen`; plus `Detect`, `LocateObject` |
| `pkg_pib_bridge` (speech bridge across domains, named poses with limits, dry run) | `packages/pkg_pib_bridge` | P3 | |
| `pkg_gestures` folder layout | `packages/pkg_gestures` | P3 | code from integrate (newer gestures) |
| mock action servers + scenarios (`all_ok`, `one_fails`, `timeout`, `abort`, `unreachable`, …) | `task_manager/mocks` | P3/P4 | profile `mock` |
| tests: `test_nav2_go`, `test_greeting`, `test_sim_integration`, `tests/stack/*` | `task_manager_pkg/test`, `tests/stack` | P2–P4 | Burr-specific tests (`test_burr_app`, Lichtblick, planner) are not taken |
| `dev/macos` pixi environment (ROS 2 Jazzy natively on the Mac) | `0198812~1:dev/macos` | P2 | Docker-free sim runs on a Mac |
| docs `OPERATIONS.md`, `DECISIONS.md`, `OPEN_ISSUES.md` | `docs/` | P0–P2 | entries taken when their code arrives |

Not taken: Burr engine and catalog (replaced by the `missions` loop + RAI), Lichtblick panel,
`pkg_llm` (llama.cpp; replaced by Ollama on the host), decision replay.

## 8. P0 gate: start of the unchanged state in profile `sim`

Not possible, for three reasons (recorded, not fixed – P0 changes no code):

1. `projectctl.bash` on `f94bc5d` has **no profiles**; there is no `sim` profile and no simulator
   package. `GEORG_SIM_MODE=true ./projectctl.bash up` would start `drive` and `slam` in
   `sim_mode`, but nothing publishes odometry, lidar or `/clock`.
2. The task manager is in `SKIP_PACKAGES`, and its compose file needs the external networks
   `pib-network` (pib-backend) and `georg_pib-network`.
3. On the development Mac used for this run, Docker Desktop does not answer
   (`docker.sock` ping times out). The same is expected to work on Lenny's Windows PC.

Consequence: the first sim start is the P2 gate.
