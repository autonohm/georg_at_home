# pkg_pib_bridge

Connects speech, listening and named poses to [pib-backend](https://github.com/pib-rocks/pib-backend).

Owner: Lenny Kossyk · Status: sim (fake pib-backend of `pkg_sim`), robot untested

- `speech/speak` and `audio/listen` expose the same actions with real or [scripted audio](../pkg_sim/sim_pib_backend/README.md).
- `pib/pose` plays a stored pose or sequence. [Arm IK](../pkg_body_kinematics/README.md) computes angles for a target instead.

## Flow

```mermaid
flowchart LR
    S[/speech/speak/] --> N(pib_bridge)
    L[/audio/listen/] --> N
    P[/pib/pose/] --> N
    N --> A[/pib-backend /play_audio_from_speech/]
    N --> R[/pib-backend /record_audio/]
    N -->|safety/apply_joint_trajectory| G(pkg_safety gate) --> J[Motor service /apply_joint_trajectory]
```

## Classes

<details>
<summary>Show class diagram</summary>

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
    listen_server
    pose_server : PoseServer | None
    speak_server
    speech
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
  class SpeechSettings {
    gender : str
    language : str
    say_join : bool
    say_timeout_s : float
    silent_after_s : float
    stt_engine : str
  }
  class WaitResult {
    name
  }
  PoseServer --* PibBridge : pose_server
  SpeechSettings --* PibBridge : speech
  Backend --o PibBridge : backend
  Backend --o PoseServer : backend
  PoseSettings --o PoseServer : settings
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `speech/speak` | `georg_speech_msgs/Speak` | action | text → `/play_audio_from_speech` (voice `M1`, `de`) |
| `audio/listen` | `georg_speech_msgs/Listen` | action | SPEECH: `/record_audio` → transcript; DOORBELL: `doorbell_topic` |
| `pib/pose` | `georg_gesture_msgs/PibPose` | action | limit-checked sequence via `safety/apply_joint_trajectory` |
| `safety/apply_joint_trajectory` | `datatypes/ApplyJointTrajectory` | client | Gated pose commands |
| `/play_audio_from_speech` | `datatypes/PlayAudioFromSpeech` | client | Speak text |
| `/record_audio` | `datatypes/RecordAudio` | client | Record audio |

`projectctl` sets `backend_domain_id` to the stack’s ROS domain. The allowlist excludes drive commands and sensor streams.

## Parameters

| [params.yaml](pib_bridge/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `backend_domain_id` | int | 0 | ROS domain of pib-backend (set by `projectctl`: the stack's domain, sim and real) |
| `doorbell_topic` | str | "" | `std_msgs/Bool` doorbell, empty = none |
| `default_gender` / `default_language` | str | `M1` / `de` | voice of pib-backend |
| `say_join` | bool | true | wait until spoken (`.env` `PIB_SAY_JOIN`) |
| `say_timeout_s` | float | 60.0 | longest wait for speaking [s] |
| `listen_silent_after_s` | float | 1.0 | pause that ends a recording [s] |
| `stt_engine` | str | `local_whisper` | speech-to-text engine of pib-backend |
| `poses_file` / `limits_file` | str | `/config/pib_*.yaml` | from `pkg_pib_model` (mounted) |
| `pose_enable` | bool | false | sim enables poses, robot defaults to dry run (`PIB_POSE_ENABLE`) |
| `pose_speed_rad_s` | float | 1.0 | joint speed for the wait between steps [rad/s] |

## Run

```bash
./projectctl.bash up sim   # starts pib_bridge and the fake pib-backend
pytest packages/pkg_pib_bridge/pib_bridge/pib_bridge
```
