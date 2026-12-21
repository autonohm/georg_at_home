# sim_pib_backend

Fake pib-backend for the sim: speaks and listens in pib-backend's own domain with scripted answers, so pib_bridge runs unchanged.

Owner: Lenny Kossyk · Status: in progress

## Flow

```mermaid
flowchart LR
    bridge[pib_bridge] -->|/play_audio_from_speech, /record_audio| fake(fake_pib_backend)
    fake --> spoken[/fake_pib_backend/spoken/]
    fake --> heard[/fake_pib_backend/heard/]
```

## Classes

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

## Interfaces

All in pib-backend's domain (`PIB_BACKEND_DOMAIN_ID`, Georg's domain +1).

| Name | ROS type | Direction |
|---|---|---|
| `/play_audio_from_speech`, `/record_audio` | pib-backend `datatypes` | fake pib-backend, domain +1 |
| `/fake_pib_backend/spoken`, `/fake_pib_backend/heard` | std_msgs/String | domain +1: what Georg said, what he "heard" |

## Parameters

| Name | Default | Meaning |
|---|---|---|
| `listen_replies` | see params.yaml | Answers /record_audio returns in turn; "" = nothing heard |
| `PIB_BACKEND_DOMAIN_ID` | from .env | Domain of pib-backend |

## Run

```bash
./projectctl.bash up sim
./projectctl.bash logs sim_pib_backend
```
