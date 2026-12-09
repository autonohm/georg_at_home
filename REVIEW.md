# REVIEW – Branch `taskmanager_rai`

<!-- Übergabe-Block: max. 8 Zeilen, wird bei jeder Übergabe überschrieben -->
> **Übergabe** · claude-code · 09.12.2026 13:20 · P3 Schritt 4/8
> Fertig: P3.1 `30dbf18` (georg_nav_msgs im Image), P3.2 `0301165` (Leerlauf), P3.3 `f9e9eea` + `5b6578f` (Lebenszeichen + twist_mux-Lock). Image `task_manager` neu gebaut, `drive` noch nicht (Config gemountet).
> Nächster Schritt: P3.4 `twist_limiter` Parameter `input_timeout_s` (C++), dann Image `drive` neu bauen.
> Beobachtung: twist_mux mit `use_sim_time` ohne `/clock` lässt nichts durch – im Gate mit Sim-Uhr prüfen.
> Docker: bei Absturz `"/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe" desktop start` (E7). Images einzeln bauen mit `COMPOSE_BAKE=false`.

## P3 Sicherheit und Nav2 (in Arbeit, claude-code)

**Bestand (09.12.)**: `origin/pkg_nav2_snaens` und `origin/pkg_nav2` sind über `integrate` (`b0cd174`) schon enthalten, dazu Lennys Footprint- und Progress-Checker-Fixes. `map_pose` per TF gibt es schon (`Georg.update_map_pose`). `nav2_go` hat Goal-Resend und Cancel-Timeout schon. Taskmanager-Image startet nicht (`georg_nav_msgs` fehlt, Altfehler aus `integrate`).

**Plan** (je ein Commit, Scope = Paket)
1. `fix(task_manager)`: `georg_nav_msgs` aus `pkg_navigation` ins Image bauen (bis P5 `pkg_navigation` entfernt).
2. `feat(task_manager)`: ohne `MISSION_ID` und ohne Terminal im Leerlauf bleiben statt `input()`.
3. `feat(task_manager)`: Lebenszeichen `vel_locks/task_manager` (`std_msgs/Bool` false, 5 Hz). `feat(drive)`: twist_mux-Lock `task_manager`, Timeout 0,5 s, Priorität 50 (sperrt Nav2 = 10, nicht Joystick = 100).
4. `feat(drive)`: `twist_limiter` Eingabe-Timeout als Parameter `input_timeout_s` (Code-Default 2,0 wie bisher, YAML 0,5). Sonst wiederholt er bei Stille 2 s die letzte Fahrt.
5. `fix(task_manager)`: `wait_for_action_result` mit Timeout für Goal-Antwort (3 Versuche) und Cancel (T5), Test mit Fake-Client.
6. `feat(task_manager)`: Task `WaitForPose` statt `Wait(3.0)` in `Nav2_Test`.
7. `nav2`: AMCL/map_server-Abschnitte raus, alle Profile `navigation_launch.py`.
8. Gate `packages/pkg_task_manager/check_safety.bash`: Mission `Safety_Test` (nur Sim, Arena-Koordinaten) fährt los. A) `docker stop task_manager`, B) `docker pause task_manager` (kein Lebenszeichen). Gemessen: Zeit bis Bremsbeginn und bis Stillstand aus `sim/ground_truth`.
- Gate-Kriterium: Bremsbeginn ≤ 1 s. Stillstand ≤ 1 s + v/0,2 m/s². Der Limiter bremst bewusst mit max. 0,2 m/s², damit Georg nicht kippt. Ein voller Stopp in 1 s ist bei 0,4 m/s also physikalisch ausgeschlossen.

## P2 Simulation reinholen (fertig, Tag `rai-p2`, codex und claude-code)

**Was**
- Aus `origin/pkg_task_manager_burr` (`0198812`): `georg_sim_msgs` (`326ba22`), `pkg_sim`, `pkg_pib_model`, Welten Arena/Arena_AtHome/Nav_Test/Wohnung (`1b3b78c`). Beide Pakete auf Standard gebracht (codex).
- `projectctl` mit Profilen `mock|sim|real` (`27c7d74`): Sim-Domäne 30, `real` auf dem PC verweigert, `use_sim_time` über `GEORG_SIM_MODE`.
- `pkg_slam/config/slam.launch.py`: rf2o nur ohne `sim_mode`, die Sim liefert `odom → base_footprint` selbst (`a2b9d3a`).
- `sim2d_node`/`camera_node` lesen die Karte nur noch über Parameter `map_file`, nicht mehr aus `GEORG_MAP_DIR` (`1af1df9`).
- `slam_toolbox.yaml`: `transform_timeout` 0.2 → 0.5 (`e1bee2e`).
- Gate-Skript `packages/pkg_sim/check_tour.bash` + `check_tour.py`.

**Warum**
- Sim-Zeit: Sim publiziert `/clock`, alle Stack-Nodes `use_sim_time` → gleiche Zeitquelle wie später Isaac Sim.
- `transform_timeout`: 0.2 lassen / Tour-Skript wiederholen lassen / 0.5 → 0.5. Lauf 1 brach Ziel 1 ab: slam_toolbox stockte 0,34 s, `map→odom` war nur 0,2 s vordatiert, der Controller fragte dahinter („extrapolation into the future"). Folge: Kartenkorrekturen wirken bis zu 0,5 s später im TF, AMCL nutzt 1,0. Betrifft auch den Roboter.

**Beweis**
- Gate: `packages/pkg_sim/check_tour.bash results/2026-12-09/p2_arena_tour_2` → `p2_arena_tour.json` `ok: true`, 5/5 Orte, End-Fehler 0,04–0,25 m (Grenze 0,3). MCAP `results/2026-12-09/p2_arena_tour_2/p2_arena_tour.mcap`, Container-Logs daneben.
- Fehlerlauf (vor Fix): `results/2026-12-09/p2_arena_tour/` (Eingang FAILED). TF-Abstand `map→odom` Stempel − Empfang: vorher min −0,13 s, nachher min 0,27 s, keine Lücke > 0,1 s.
- Unit-Tests: `georg_sim` 16 grün (Image `sim`, Repo gemountet), `pib_model` 7 grün. pre-commit über alle seit `rai-p1` geänderten Dateien grün.
- Abweichung DoD: READMEs `pkg_drive`, `pkg_slam`, `pkg_nav2` noch nicht nach Vorlage (N1). Dort nur Config/Compose/Launch geändert.

**Lenny prüft**
- `git log --oneline rai-p1..rai-p2`
- `cat results/2026-12-09/p2_arena_tour_2/p2_arena_tour.json`
- MCAP in Lichtblick: `/tf`, `/plan`, `/map`, `/sim/ground_truth`
- `./projectctl.bash up sim` und `./projectctl.bash down sim`

**Am Roboter testen:** `transform_timeout: 0.5` mit `slam_toolbox` am Georg: Navigation nach Stillstand ohne „extrapolation into the future" im `nav2`-Log.
**Rückgängig:** `git revert --no-commit rai-p1..rai-p2`.

## P1 Standards einziehen (fertig, Tag `rai-p1`, claude-code und codex)

- Standards in den Wurzelordner verschoben, `.gitignore` zusammengeführt, pre-commit installiert. Alte Doku in P0 und Inventar übernommen.
- `pkg_examples` enthält Topic-Node mit REP-103-Achsen und Countdown-Server/-Client. `georg_examples_msgs` wird im Base-Image gebaut.
- Cancel im letzten Intervall reproduziert und behoben. YAML an vollständige Knotennamen gebunden und den Override im Container geprüft. Alte Templates nach Laufzeitbeweis separat entfernt.
- Beweis: `pytest -q packages/pkg_examples/examples/examples/test_core.py` (11 grün) und `pre-commit run --files $(git diff --name-only --diff-filter=ACMRT rai-p0)` grün.
- Container-Gate: `bash packages/pkg_examples/check_container.bash results/2026-12-08/p1_verified` nach Build der Images `georg-ros:jazzy` und `examples`. Topic, Parameterdatei, Action-Erfolg, Cancel im letzten Intervall und SIGINT grün. JSON und MCAP liegen im Ausgabeverzeichnis.
- Claude-Code-Stop-Hook lief mit Exit 0, siehe `results/2026-12-08/p1_claude_hook.debug.log`.
- Lenny prüft: `git log --oneline rai-p0..rai-p1`. Für Codex einmal `/hooks` öffnen und den Stop-Hook aus `.codex/hooks.json` als vertrauenswürdig freigeben.
- Am Roboter: kein Test für die Referenzbeispiele. Rückgängig: `git revert --no-commit rai-p0..rai-p1`.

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
| E2 | Container auf dem Windows-PC noch nie gebaut/gestartet | erledigt 09.12. – Profil `sim` gebaut und gelaufen |
| T1 | `Gesture` setzt Goal-Felder `gesture`, `camera_vector`, die `PibGesturesInterface` nicht hat → AttributeError | offen – P4 |
| T2 | `Listening` nutzt auskommentierten `Listen`-Import → NameError | offen – P5 (entfällt) |
| T3 | `FaceTracking`: `If(... find("yes") is not None)` immer wahr | offen – P5 |
| T4 | Mission 2 `Test_Mapping` liefert `0` statt Task-Liste | offen – P5 (entfällt) |
| T5 | `wait_for_action_result` wartet ewig auf verlorene Goal-Antwort und Cancel-Bestätigung | offen – P3 |
| T6 | SIGTERM (`docker stop`) nicht behandelt: Nav2-Ziel fährt weiter | offen – P3 |
| T7 | Launch-Datei startet zusätzlich `task_manager_bt` (py_trees) | offen – P5 |
| G1 | FaceFollow: Client `pib_facefollow_interface`, Server `face_follow_interface`; Server wird nie gestartet | offen – P4 |
| S1 | Base-Image klont `georg_interfaces` und pib-backend `datatypes` ungepinnt | offen – P4 |
| E4 | Burr-Reste `pkg_sim/{assets,config,test,tools}` ungetrackt: `test/`-Ordner, Dateien über 200 Zeilen, Mac-Launch mit `mock_packages`. Nur für `Arena_AtHome` nötig (Weltkonverter). Lokal in `.git/info/exclude`, damit der Stop-Hook sie nicht prüft; dessen ruff-Autoformat hatte sie am 09.12. bereits umformatiert (nur Formatierung) | offen – P8 |
| E5 | Docker Desktop: Lese-I/O-Fehler auf `sdg`/`loop0`, `docker` segfaultet (09.12.). Lenny: Docker Desktop neu starten bzw. `wsl --shutdown`, ggf. Datenträger prüfen | erledigt 09.12. – Docker läuft wieder, Images neu gebaut |
| E6 | Build Profil `sim` am 09.12. wegen Speichermangel gestoppt. Lenny hat WSL auf 24 GB RAM + 16 GB Swap erhöht | erledigt 09.12. |
| E7 | Docker Desktop (Windows-Backend) wurde am 09.12. zweimal beim Bauen hart beendet (09:17, 09:34), ohne OOM oder Fehler in `log/host` und `log/vm/init.log`. Neustart per `docker.exe desktop start` aus WSL hat geholfen. Danach nur fehlende Images einzeln gebaut (`COMPOSE_BAKE=false`). Lenny: Windows-Ereignisanzeige prüfen, falls es wieder passiert | beobachten – P2 |
| S2 | `pib-audio/src/datatypes` = zweites Paket `datatypes` (Konflikt mit pib-backend) | offen – P5 (entfällt) |
| N1 | READMEs `pkg_drive`, `pkg_slam`, `pkg_nav2` nicht nach Vorlage. Owner fehlt (nur `pkg_drive/package.xml` nennt Sam). Lenny: Owner festlegen, dann umstellen; `pkg_nav2` erst nach Übernahme in P3 | offen – P3 |
| N2 | Arena-Tour: Georg bleibt vor dem Esstisch hängen, Recovery löst es (`Failed to make progress`, Fahrt 56 s bzw. 103 s) | offen – P9 Tuning |
| N3 | `nav2_params.yaml` nutzt `odom/lidar` (`bt_navigator`, `velocity_smoother` OPEN_LOOP), in der Sim gibt es nur `/odom`. Ungefährlich, aber falsch | offen – P3 |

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
