# REVIEW – Branch `taskmanager_rai`

<!-- Übergabe-Block: max. 8 Zeilen, wird bei jeder Übergabe überschrieben -->
> **Übergabe** · Agent: claude-code · 2026-12-08 22:10 · Phase P1, Schritt 3/4
> Fertig: Standards im Wurzelordner, `docs/` → `REVIEW.md`, `pkg_interfaces/georg_examples_msgs` (Countdown.action), Base-Image baut `pkg_interfaces` mit.
> Läuft: Neubau `georg-ros:jazzy`. Nächster Schritt: neues Paket `packages/pkg_examples/examples/` (core + Topic-Node + Countdown-Server/-Client), dann alte `pib_*_template` in eigenem Commit löschen.
> Annahmen: Owner von `pkg_examples` = Lenny (Paket wird hier neu gebaut, vorher kein Owner). Host-Tools: pylint/pytest per `uv tool install`.

## P1 Standards einziehen (in Arbeit, claude-code)

**Plan (writing-plans, kurz)**
1. ✅ `georg-code-standards/` in den Wurzelordner verschieben, `.gitignore` zusammenführen, `pre-commit install`.
2. ✅ `docs/` in `REVIEW.md` zusammenführen (P0-Abschnitt + Inventar), Phasennummern umschreiben, `docs/` löschen.
3. `pkg_examples`: `examples/` (ament_python, `core.py` + Topic-Node + Action-Server/-Client nach Vorlage),
   Action-Interface nach `pkg_interfaces/georg_examples_msgs`; README nach Vorlage, Diagramm generiert.
4. Gate: pre-commit über alle neuen/geänderten Dateien; `pkg_examples` im ROS-Container (Topic, Action, Abbrechen);
   Stop-Hook einmal auslösen; `results/<datum>/p1_examples.json`. Tag `rai-p1`.

**Was**
- Wurzel: `AGENTS.md`, `CLAUDE.md`, `.pylintrc`, `ruff.toml`, `.pre-commit-config.yaml`, `.claude/settings.json`,
  `.codex/hooks.json`, `scripts/`, `templates/` (unverändert verschoben); `.gitignore` + `results/`, `.env`.
- `docs/rai/*`, `docs/*.md` → Abschnitte „P0" und „Inventar" unten; `docs/` gelöscht. `PLAN.md` ersetzt `docs/rai/PLAN.md`.

**Warum**
- Alter Plan `docs/rai/PLAN.md` vs. neuer `PLAN.md` im Wurzelordner → neuer gilt (steht in `PLAN.md` P0) → alte Datei gelöscht.

**Lenny prüft**
- `git log --oneline rai-p0..HEAD`
- Codex: einmal `/hooks` öffnen und den Stop-Hook aus `.codex/hooks.json` als vertrauenswürdig freigeben.

## P0 Bestandsaufnahme (fertig, Tag `rai-p0`, claude-code)

**Was:** nur Doku, kein Code. Inventar von `integrate/pib-backend` (`f94bc5d`) und der Burr-Vorlagen (Abschnitt „Inventar").

**Warum**
- D2: (a) Burr nehmen und Gehirn tauschen vs. (b) `integrate` als Basis, Burr-Infrastruktur paketweise übernehmen
  → (b) → Task-Schleife aus `integrate` bleibt `missions`-Modus; jede Übernahme als eigener Verschiebe-Commit.
- D1: Branch hatte `integrate/pib-backend` als Upstream → Upstream entfernt → Push nur `git push -u origin taskmanager_rai`.

**Beweis:** Gate „unveränderter Stand startet im Profil sim" nicht möglich: `f94bc5d` hat kein Profil `sim`, keinen
Simulator, Taskmanager in `SKIP_PACKAGES` mit externen Netzen. Erster Sim-Start = P2-Gate.

**Rückgängig:** `git revert --no-edit f94bc5d..rai-p0`

**Offene Punkte**

| ID | Punkt | Status |
|---|---|---|
| E1 | Docker Desktop auf dem Entwicklungs-Mac antwortete nicht (nicht neu gestartet) | info – Lenny bei Bedarf |
| E2 | Container auf dem Windows-PC noch nie gebaut/gestartet | offen – P2 |
| T1 | `Gesture` setzt Goal-Felder `gesture`, `camera_vector`, die `PibGesturesInterface` nicht hat → AttributeError | offen – P4 |
| T2 | `Listening` nutzt auskommentierten `Listen`-Import → NameError | offen – P5 (entfällt) |
| T3 | `FaceTracking`: `If(... find("yes") is not None)` immer wahr | offen – P5 |
| T4 | Mission 2 `Test_Mapping` liefert `0` statt Task-Liste | offen – P5 (entfällt) |
| T5 | `wait_for_action_result` wartet ewig auf verlorene Goal-Antwort und Cancel-Bestätigung | offen – P3 |
| T6 | SIGTERM (`docker stop`) nicht behandelt: Nav2-Ziel fährt weiter | offen – P3 |
| T7 | Launch-Datei startet zusätzlich `task_manager_bt` (py_trees) | offen – P5 |
| G1 | FaceFollow: Client `pib_facefollow_interface`, Server `face_follow_interface`; Server wird nie gestartet | offen – P4 |
| S1 | Base-Image klont `georg_interfaces` und pib-backend `datatypes` ungepinnt | offen – P4 |
| S2 | `pib-audio/src/datatypes` = zweites Paket `datatypes` (Konflikt mit pib-backend) | offen – P5 (entfällt) |

## Inventar (Stand `f94bc5d`, gekürzt)

**Pakete:** `docker_base_image` (Basis; Refs pinnen P4) · `pkg_drive` (twist_mux/limiter, `sim_mode`; Heartbeat-Sperre P3) ·
`pkg_slam` (Lidar, rf2o, slam_toolbox; Karten nach `pkg_slam/maps` P2) · `pkg_nav2` (AMCL + map_server → `origin/pkg_nav2`, P3) ·
`pkg_urdf` · `pkg_face_ui` (X11, nicht in `sim`) · `pkg_viz` (RViz, optional) · `pkg_task_manager` (in `SKIP_PACKAGES`; wird aufgeteilt) ·
`pkg_object_detection` (YOLO über pib-backend, P7) · `pkg_examples` (Vorbild, P1) · `pkg_speech` (nur README).
`projectctl.bash` hat keine Profile, zwei Netze, `ROS_DOMAIN_ID` Standard (0).

**Taskmanager-Kern:** `main.py` (Mission in Thread, kein SIGTERM) · `mission_selector.py` (Nummern aus `MISSION_ID`/`input()` → String-IDs + Services, P5) ·
`task_manager.py` (Queue, `If`, Priority-Retry → `missions`-Engine) · `Georg.py` (alle Clients, TF `map→base_footprint` → `map_pose`; `greet_action_client` doppelt) ·
`tasks/timeout_watcher.py` (T5) · `tasks/nav2_go.py` (Muster für alle Actions).

**Tasks → Ziel-Fähigkeit:** `If`/`Wait`/`Remember`/`ReturnToIdle` → L3 · `Speak` (`/play_audio_from_speech`) und `Listen` (`/record_audio`)
→ L0 `Speak`/`Listen` + `pkg_pib_bridge` · `NavigatePose` → Nav2 `navigate_to_pose` · `NavigateObject`/`NavigateRoom` (alter A*-Stack) → Ortsliste + Nav2 ·
`Gesture*` (`pib_gestures_interface`) und `FaceFollow` → `pkg_gestures` · Start/Stop Face-/ObjectDetection (`/start_model`, `/stop_model`)
und `DescribeScene` (`/detections/<model>`) → `pkg_perception` (`Detect`, `LocateObject`); Satzbau bleibt L3.

**Missionen:** portieren (P5): `greeting` (+ GreetPerson), `party_reception`, `face_tracking` (T3), `nav2_test`, `describe_scene` (+ Georg-Modell als Parameter).
Entfallen: `StartTaskManager`, `Test_Mapping`; Start/Stop-Detection geht in Perception auf (P7).

**Altlasten (P5 entfernen):** verschachtelte Altkopie `georg_task_manager/georg_task_manager/georg_task_manager/`, `bt/`, `tasks_bt/`,
34 getrackte `__pycache__`, `pkg_navigation`, `pib-audio`, `audio/say`-Publisher, `maps/Nav_Test.yaml` im Taskmanager.

**Aus `origin/pkg_task_manager_burr` übernehmen:** `projectctl`-Profile `mock`/`sim`/`real` + Root-`compose.yaml` (P2) · `pkg_sim`
(`sim2d`, `simmj`, `sim_camera`; `sim/ground_truth`, `sim/reset`, `/sim/set_world`) (P2) · `georg_sim_msgs` (P2) · `pkg_pib_model` (P2) ·
Welten `Nav_Test`, `Arena`, `Wohnung` (P2) · Nav2-Launch + MPPI-Omni-Parameter, auch `origin/pkg_nav2` (P3) · `pkg_interfaces`-Layout,
`pkg_pib_bridge`, Mock-Server + Szenarien (P4) · Tests `test_nav2_go`, `test_greeting`, `test_sim_integration`, `tests/stack/*` (P2–P5) ·
`dev/macos` pixi (P2). **Nicht:** Burr-Engine/Katalog, Lichtblick-Panel, `pkg_llm`, decision replay (prüfen in P8).
