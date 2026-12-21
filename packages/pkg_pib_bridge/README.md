# pkg_pib_bridge

Bridge between Georg's stack and [pib-backend](https://github.com/pib-rocks/pib-backend): speech, listening and named poses, with a fixed allowlist.

Owner: Lenny Kossyk · Status: sim (fake pib-backend of `pkg_sim`), robot untested

Question: why speech/speak why not pib_backend_bridge/speak or  pib_backend_bridge/listen und was macht pib/pose wichtig für gestures ? oder den echten roboter ? genrell in blick auf Inversekinematiks und cuRobo und all das wie vile sinn amcht das noch für die zukunft ? (Check elenas branch / repo 
## Flow

```mermaid
flowchart LR
    S[/speech/speak/] --> N(pib_bridge)
    L[/audio/listen/] --> N
    P[/pib/pose/] --> N
    N --> A[/pib-backend /play_audio_from_speech/]
    N --> R[/pib-backend /record_audio/]
    N -->|safety/apply_joint_trajectory| G(pkg_safety gate) --> J[/pib-backend /apply_joint_trajectory/]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class Backend {
    joints
    record
    say
    next_doorbell() Future
    on_doorbell(msg: Bool) None
  }
  class PibBridge {
    backend : Backend | None
    backend_domain_id
    doorbell_topic
    gender
    language
    listen_server
    pose_server : PoseServer | None
    say_join
    say_timeout_s
    silent_after_s
    speak_server
    stt_engine
    connect(backend: Backend) None
    on_listen(goal_handle: ServerGoalHandle) Listen.Result
    on_speak(goal_handle: ServerGoalHandle) Speak.Result
  }
  class PoseServer {
    backend
    node
    server
    settings
    on_goal(goal: PibPose.Goal) GoalResponse
    on_pose(goal_handle: ServerGoalHandle) PibPose.Result
  }
  class PoseSettings {
    enable : bool
    library : dict
    limits : dict
    speed_rad_s : float
  }
  class WaitResult {
    name
  }
  PoseServer --* PibBridge : pose_server
  Backend --o PibBridge : backend
  Backend --o PoseServer : backend
  PoseSettings --o PoseServer : settings
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `speech/speak` | `georg_speech_msgs/Speak` | action | text → `/play_audio_from_speech` (voice `M1`, `de`) |
| `audio/listen` | `georg_speech_msgs/Listen` | action | SPEECH: `/record_audio` → transcript; DOORBELL: `doorbell_topic` |
| `pib/pose` | `georg_gesture_msgs/PibPose` | action | where stack and pib-backend share a domain (robot, sim): pose → `safety/apply_joint_trajectory` (gate) → `/apply_joint_trajectory`, limits checked, dry run by default |

One process, two ROS domains (stack `ROS_DOMAIN_ID`, pib-backend `backend_domain_id`). No drive commands, no sensor data cross.

## Parameters

Question:  ja da es gibt auf meinem mac oder so eben da eigentlich schon so gut wie fertig da eher die frage gehört das wirklich in die bridge oder in eine eigenes package maybe über package mässig richtung sonstiges weil pkg_oorbell als eigenes bissl weird.

| Name | Type | Default | Meaning |
|---|---|---|---|
| `backend_domain_id` | int | 0 | ROS domain of pib-backend (set by `projectctl`: the stack's domain, sim and real) |
| `doorbell_topic` | str | "" | `std_msgs/Bool` doorbell; empty = none |
| `default_gender` / `default_language` | str | `M1` / `de` | voice of pib-backend |
| `say_join` | bool | true | wait until spoken (`.env` `PIB_SAY_JOIN`) |
| `say_timeout_s` | float | 60.0 | longest wait for speaking [s] |
| `listen_silent_after_s` | float | 1.0 | pause that ends a recording [s] |
| `stt_engine` | str | `local_whisper` | speech-to-text engine of pib-backend |
| `poses_file` / `limits_file` | str | `/config/pib_*.yaml` | from `pkg_pib_model` (mounted) |
| `pose_enable` | bool | false | send poses to the servos (`.env` `PIB_POSE_ENABLE`) |
| `pose_speed_rad_s` | float | 1.0 | joint speed for the wait between steps [rad/s] |

## Run

```bash
./projectctl.bash up sim   # starts pib_bridge and the fake pib-backend
cd pib_bridge && pytest pib_bridge
```
