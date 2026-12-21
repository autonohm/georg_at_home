# sim_pib_backend

Answers speech and recording requests with scripted replies in simulation.

Owner: Lenny Kossyk · Status: in progress

- Edit [listen_replies](config/params.yaml) to change the conversation. [pib_model and MuJoCo](../README.md#flow) handle simulated motors separately.

## Flow

```mermaid
flowchart LR
    bridge[pib_bridge] -->|/play_audio_from_speech, /record_audio| fake(fake_pib_backend)
    fake --> spoken[/fake_pib_backend/spoken/]
    fake --> heard[/fake_pib_backend/heard/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class FakePibBackend {
    heard_pub
    next_reply : int
    record_server
    replies : list
    say_service
    spoken_pub
    on_record(goal_handle: ServerGoalHandle) RecordAudio.Result
    on_speak(request: PlayAudioFromSpeech.Request, response: PlayAudioFromSpeech.Response) PlayAudioFromSpeech.Response
  }
```
<!-- diagram:end -->

</details>

## Interfaces

`projectctl` sets `PIB_BACKEND_DOMAIN_ID` to Georg’s sim domain.

| Name | ROS type | Direction |
|---|---|---|
| `/play_audio_from_speech` | `datatypes/PlayAudioFromSpeech` | service |
| `/record_audio` | `datatypes/RecordAudio` | action |
| `/fake_pib_backend/spoken`, `/fake_pib_backend/heard` | std_msgs/String | out · spoken text and scripted replies |

## Parameters

| [params.yaml](config/params.yaml) | Default | Meaning |
|---|---|---|
| `listen_replies` | see params.yaml | Answers /record_audio returns in turn; "" = nothing heard |
| `PIB_BACKEND_DOMAIN_ID` | sim domain | Domain of pib-backend |

## Run

```bash
./projectctl.bash up sim
./projectctl.bash logs sim_pib_backend
```
