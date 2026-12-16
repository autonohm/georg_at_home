# Plan: Missionen nur noch als Behavior Tree

**Ziel.** Jede Mission ist eine XML-Datei in BTView. Der Task Manager startet und meldet nur noch.
Blöcke rufen Georgs ROS-Schnittstellen direkt auf. Sicherheit sitzt an der Bewegung, nicht beim Aufrufer.

**Versionen.** ROS 2 Jazzy · BehaviorTree.CPP 4.11.0 · BehaviorTree.ROS2 `72a3bf5` (gepatcht) · BTView 0.9.0

## Aufbau

```text
BTView ──XML──▶ pkg_mission_runner/mission_runner/config/missions/<id>.xml
task_manager ──ExecuteTree──▶ mission_runner ──Actions/Services──▶ Sprache, Gesten, Nav2, Kamera
     ▲ start/cancel/list, mission_status        └──▶ task_manager/task_events
     └─ Agent ──direkt──▶ Sprache, Gesten, Nav2, Wahrnehmung
pkg_safety ──Lock / Gate / Nav2-Cancel──▶ Motoren (Basis und Arme)
```

| Paket | Aufgabe |
|---|---|
| `pkg_mission_runner` | Tickt Bäume, alle Blöcke (C++), SubTrees `DriveTo`, `LookAround`, Task-Ereignisse |
| `pkg_task_manager` | `start/cancel/list_missions`, `mission_status`, Orts-Service, RAI-Agent |
| `pkg_safety` | `motion_gate`: Totmannschalter, `twist_mux`-Lock, Arm-Gate, bricht Nav2-Ziele ab, meldet auf `safety/motion_decisions` |
| `pkg_object_detection` | `perception/describe_scene` (Logik aus `scene_text.py`) |

## Blöcke

| Block | Schnittstelle |
|---|---|
| `Speak(text)` · `Listen(wait_s → text)` | `speech/speak` · `audio/listen` |
| `Gesture(gesture, side, mode, hand, x/y/z_mm)` | `pib_gestures_interface` |
| `StartDetection(model)` · `StopDetection(model)` | `/start_model` · `/stop_model` |
| `DescribeScene(model → text)` | `perception/describe_scene` |
| `Wait(seconds)` | Node-Uhr (Sim-Zeit) |
| `HeardWords(text, words, max_words)` · `ExtractName(text → name)` | Bedingung / Textlogik |
| intern: `PlacePose`, `NavigateToPose`, `Spin` | `places/get_pose`, Nav2 |

- **`DriveTo(place)`** = `PlacePose` → `NavigateToPose` → zum Möbel drehen.
- **`LookAround`** = `Spin(2π)`.
- Verzweigen, Merken, Wiederholen: `Fallback`, `Script`/Blackboard, `RetryUntilSuccessful`.
- Nackte Fahrblöcke stehen nicht in der BTView-Palette.

## Sicherheit

- `safety/operator_enable` (Bool) ist ein Totmannschalter, Gerät noch offen (Knopf, Laptop, Notaus).
- Freigabe = `auto_approve` (Sim) **oder** innerhalb der letzten 0,5 s ein `true` empfangen.
- Basis zusätzlich nur, solange `task_manager/heartbeat` und `mission_runner/heartbeat` kommen (statt eigenem twist_mux-Lock des Task Managers). Ein toter Auftraggeber kann sein Nav2-Ziel nicht mehr abbrechen; so fährt Georg auch nach dessen Neustart nicht weiter.
- Kein `ConfirmMotion`: Ohne Freigabe sperrt das Lock die Basis, `motion_gate` bricht laufende Nav2-Ziele ab und meldet den Grund auf `safety/motion_decisions`. Der Joystick bleibt frei.
- Gilt für **jede** Bewegung. Fahren läuft über das `twist_mux`-Lock. Arme, Hände und Kopf laufen über `safety/apply_joint_trajectory` (in `motion_gate`, leitet nur bei Freigabe an `/apply_joint_trajectory` weiter). Alle Arm-Clients (Gesten, Kopfnachführung, `arm/move_to_pose`, `pib/pose`) nutzen das Gate.

## Agent

- Der Agent ruft alles direkt auf, auch Fahren (`navigate_to_pose`) und Umschauen (`spin`), weil Safety an den Motoren sitzt.
- Den Grund einer Ablehnung liest er von `safety/motion_decisions`.
- Der Runner führt nur Missionsdateien aus. Freigegebene Missionen startet der Agent über `run_mission`.

## Schritte

1. Owner in README und `package.xml` korrigieren.
2. Safety: Totmannschalter, `velocity_lock` mit `twist_mux` in `pkg_drive`, Arm-Gate, Nav2-Cancel.
3. `perception/describe_scene` in `pkg_object_detection`.
4. Runner: Blöcke, SubTrees, Task-Ereignisse, Argumente über `payload`.
5. Task Manager: Orts-Service, Agent ruft direkt auf, Missionen nur noch XML.
6. Löschen: `tasks/`, `mission_selector.py`, `missions/`, `tree_tasks.py`, `RunTask.action`, `ConfirmMotion.srv`.
7. `validate/`-Checks und READMEs anpassen.

## Offen

- Sim-Nachweis: Daran wird parallel gearbeitet. Bis dahin gilt „nur Unit-Tests“.
- Gerät für den Totmannschalter.
- `priority_test` entfällt (Priorität gibt es im BT nicht mehr).
- Lücke: pib-SDK-Gesten (pib-sdk-service → rosbridge) laufen am Arm-Gate vorbei.
- Nav2-Cancel bei Ablehnung ist noch nicht in der Sim geprüft.
