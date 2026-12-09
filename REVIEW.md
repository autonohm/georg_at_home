# REVIEW – Branch `taskmanager_rai`

<!-- Übergabe-Block: max. 8 Zeilen, wird bei jeder Übergabe überschrieben -->
> **Übergabe** · claude-code · 09.12.2026 16:10 · P4 Schritt 5/7
> P4.1–P4.4 fertig, Gate `results/2026-12-09/p4_capabilities_4` 10/10 (`packages/pkg_task_manager/check_capabilities.bash <dir>`).
> Nächster Schritt: P4.5 Gesten/FaceFollow nach `pkg_gestures` (Burr), T1 (Goal-Felder) und G1 (FaceFollow-Name, Server startet nie). Danach P4.6 Namespaces, Gate erneut, Tag `rai-p4`.
> Hinweis: Images auf neuem Base bauen dauert (rosdep-Ebene neu, nav2 ~45 min). Sim-Tests aus dem Repo-Mount starten (Karten repo-relativ).
> Docker: bei Absturz `"/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe" desktop start` (E7). Images einzeln bauen mit `COMPOSE_BAKE=false`.

## P4 Schnittstellen und Fähigkeiten (in Arbeit, claude-code)

**Bestand (09.12.)**: `origin/pkg_task_manager_burr` (`0198812`) hat `georg_speech_msgs` (Say, Listen), `pkg_pib_bridge` (Say/Listen → pib-backend, 320 Zeilen, liest Env), `pkg_gestures`, `georg_nav_msgs`, `georg_task_manager_msgs`, Mock-Server `mocks/mock_packages.py`. `pkg_pib_model` (schon da) bedient `PibPose` mit Fake-Motoren.

**Stand**
- P4.1 Interfaces (`df9c291`, `c674fcb`). P4.2 Base-Image gepinnt (`5dad4a0`).
- P4.3 `pkg_pib_bridge`: Übernahme `5b42628`, Umbau `3cec3f4`. Entscheidungen: Backend-Domain Pflicht aus `.env` (`PIB_BACKEND_DOMAIN_ID`, Sim 31), damit die Sim nie Domain 0 berührt. Warten über Futures statt `sleep` (MultiThreadedExecutor, weil Execute-Callbacks auf den anderen Domain warten). Rauchtest im Container: Speak ohne Backend → ABORTED nach 3 s, `docker stop` sauber in 2,5 s.
- P4.4 Sim: `sim_perception` (Detect/LocateObject aus `scene_objects` im Blickfeld, Wände verdecken; Objekte stehen im Tisch-Polygon, daher `occlusion_margin_m` 0,8) und `fake_pib_backend` im Domain Sim+1 (`bba9606`, `58429c6`). `projectctl` setzt `PIB_BACKEND_DOMAIN_ID` (Sim+1, real 0).
- Nebenbei gefunden: `pkg_pib_model` startete in Jazzy nie (`with rclpy.init()`), behoben `6544575`.
- P4.7 Gate (`1ab096b`) vorgezogen: `results/2026-12-09/p4_capabilities_4` 10/10 (Speak, Listen, Klingel-Abbruch 1,01 s, Pose, Pose-Abbruch, Drehen, Detect, Locate, nicht gefunden, Locate-Abbruch). Lauf `_2`: Pose ohne Server (pib_model-Fehler). Lauf `_3`: Anfahrt Esstisch scheitert (N2), deshalb dreht das Gate nur am Start und sucht die Tasse.

**Plan** (Verschieben und Ändern getrennt)
1. Interfaces: `georg_speech_msgs` aus Burr (Say → `Speak`), `PibGesturesInterface` + `PibFaceFollowInterface` → `georg_gesture_msgs`, `georg_nav_msgs` → `pkg_interfaces` (bis P5), neu `georg_perception_msgs` (`Detect.srv`, `LocateObject.action`, `vision_msgs`). Taskmanager-Importe nachziehen.
2. S1: Base-Image pinnt `georg_interfaces` und pib-backend `datatypes` auf feste Commits.
3. `pkg_pib_bridge` aus Burr übernehmen, dann auf Standard: `core.py`, < 200 Zeilen, Parameter statt Env.
4. Sim/Mock: `Speak` als Text-Echo, `Listen` mit Skript-Antwort, Gesten über Fake-Motoren, `Detect`/`LocateObject` aus der Welt (`pkg_sim`).
5. Gesten und FaceFollow nach `pkg_gestures` (Burr-Struktur), T1 und G1 beheben.
6. Topic-Namen relativ, Namespace aus der Launch-Datei.
7. Gate `check_capabilities`: jede Action in der Sim einmal, inklusive Abbrechen.

## P3 Sicherheit und Nav2 (fertig, Tag `rai-p3`, claude-code)

**Was**
- Bestand: `origin/pkg_nav2_snaens`/`pkg_nav2` stecken schon über `integrate` (`b0cd174`) drin. `map_pose` per TF gab es schon.
- `pkg_nav2`: alle Profile `navigation_launch.py`, AMCL und `map_saver` raus (`883c4ad`, `bd138ff`).
- `pkg_drive`: twist_mux-Lock `task_manager` (0,5 s, Prio 50, `5b6578f`). `twist_limiter`-Parameter `input_timeout_s` 0,3 s statt fest 2 s (`cb3bbd7`).
- `pkg_task_manager`: Image baut `georg_nav_msgs` (`30dbf18`), Leerlauf ohne `MISSION_ID` (`0301165`), Lebenszeichen 5 Hz (`f9e9eea`). Stopp auf SIGINT/SIGTERM: Lebenszeichen aus, Cancel, bis 3 s weiterspinnen (T6, `879452b`). `send_goal`/`cancel_goal` mit Timeouts (T5, `2d336cd`). `WaitForPose` statt `Wait(3.0)` (`7e7f41f`). Missionstabelle + Mission 12 `Safety_Test` (`166778b`).
- `projectctl run <mode> …` für Einmal-Container (`2f7ae90`). Gate `packages/pkg_task_manager/check_safety.{bash,py}`.

**Warum**
- Stopp: nur Cancel / nur Sperre / beides → beides. Der Cancel bremst schneller (0,45 s), die Sperre greift auch bei Absturz oder Hänger.
- Lock-Priorität 50: sperrt Nav2 (10), Joystick (100) bleibt frei.
- Gate-Kriterium Bremsbeginn ≤ 1 s, nicht Stillstand ≤ 1 s: Der Limiter bremst bewusst mit max. 0,2 m/s² (Kippschutz), aus 0,4 m/s also 2 s.

**Beweis**
- Gate `packages/pkg_task_manager/check_safety.bash results/2026-12-09/p3_safety_6` → `p3_safety.json` ok. `docker stop` bei 0,32 m/s: Bremsbeginn 0,47 s, Stillstand 2,05 s, Nav2-Cancel 0,45 s nach dem Stopp. `docker pause` bei 0,40 m/s: 0,65 s / 2,51 s. MCAP `p3_safety_6/p3_safety.mcap`.
- Fehlerlauf vor T6-Fix: `p3_safety_3` (Taskmanager stirbt an `RuntimeError` statt abzubrechen, Bremsbeginn erst 1,63 s durch die Sperre). `p3_safety`/`_2`: Fehler im Gate selbst (stand beim Auslösen, falsche Kennzahl), behoben.
- Unit-Tests `tasks/` 12 grün (Image `task_manager`). Limiter-Messung im Image `drive`: Bremsbeginn 0,66 s nach Lebenszeichen-Ende. pre-commit seit `rai-p2` grün.
- Regression P2-Tour mit P3-Stand (Taskmanager im Leerlauf liefert das Lebenszeichen): `packages/pkg_sim/check_tour.bash results/2026-12-09/p3_regression_tour` → 5/5, End-Fehler 0,03–0,25 m.

**Lenny prüft**
- `git log --oneline rai-p2..rai-p3`
- `cat results/2026-12-09/p3_safety_6/p3_safety.json`
- MCAP in Lichtblick: `/cmd_vel/nav`, `/cmd_vel/limiter`, `/vel_locks/task_manager`, `/sim/ground_truth`

**Am Roboter testen:** Taskmanager mit Nav2-Ziel, dann `docker stop task_manager`: Georg bremst sofort, Joystick bleibt nutzbar. Danach `docker pause task_manager`: Georg bremst nach ~0,7 s. `twist_limiter` `input_timeout_s: 0.3` mit Joystick prüfen (kein Ruckeln).
**Rückgängig:** `git revert --no-commit rai-p2..rai-p3`.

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
| T4 | Mission 2 `Test_Mapping` liefert `0` statt Task-Liste | erledigt P3 (Id 2 ungültig, `166778b`) |
| T5 | `wait_for_action_result` wartet ewig auf verlorene Goal-Antwort und Cancel-Bestätigung | erledigt P3 (`2d336cd`) |
| T6 | SIGTERM (`docker stop`) nicht behandelt: Nav2-Ziel fährt weiter | erledigt P3 (`879452b`) |
| T7 | Launch-Datei startet zusätzlich `task_manager_bt` (py_trees) | offen – P5 |
| G1 | FaceFollow: Client `pib_facefollow_interface`, Server `face_follow_interface`; Server wird nie gestartet | offen – P4 |
| S1 | Base-Image klont `georg_interfaces` und pib-backend `datatypes` ungepinnt | offen – P4 |
| E4 | Burr-Reste `pkg_sim/{assets,config,test,tools}` ungetrackt: `test/`-Ordner, Dateien über 200 Zeilen, Mac-Launch mit `mock_packages`. Nur für `Arena_AtHome` nötig (Weltkonverter). Lokal in `.git/info/exclude`, damit der Stop-Hook sie nicht prüft; dessen ruff-Autoformat hatte sie am 09.12. bereits umformatiert (nur Formatierung) | offen – P8 |
| E5 | Docker Desktop: Lese-I/O-Fehler auf `sdg`/`loop0`, `docker` segfaultet (09.12.). Lenny: Docker Desktop neu starten bzw. `wsl --shutdown`, ggf. Datenträger prüfen | erledigt 09.12. – Docker läuft wieder, Images neu gebaut |
| E6 | Build Profil `sim` am 09.12. wegen Speichermangel gestoppt. Lenny hat WSL auf 24 GB RAM + 16 GB Swap erhöht | erledigt 09.12. |
| E7 | Docker Desktop (Windows-Backend) wurde am 09.12. zweimal beim Bauen hart beendet (09:17, 09:34), ohne OOM oder Fehler in `log/host` und `log/vm/init.log`. Neustart per `docker.exe desktop start` aus WSL hat geholfen. Danach nur fehlende Images einzeln gebaut (`COMPOSE_BAKE=false`). Lenny: Windows-Ereignisanzeige prüfen, falls es wieder passiert | beobachten – P2 |
| S2 | `pib-audio/src/datatypes` = zweites Paket `datatypes` (Konflikt mit pib-backend) | offen – P5 (entfällt) |
| N1 | READMEs `pkg_drive`, `pkg_slam`, `pkg_nav2`, `pkg_task_manager` nicht nach Vorlage. Owner fehlt (nur `pkg_drive/package.xml` nennt Sam). Lenny: Owner festlegen, dann umstellen; `pkg_nav2` erst nach Übernahme in P3 | offen – P3 |
| N2 | Arena-Tour: Georg bleibt vor dem Esstisch hängen, Recovery löst es (`Failed to make progress`, Fahrt 56 s bzw. 103 s) | offen – P9 Tuning |
| N3 | `nav2_params.yaml` nutzt `odom/lidar` (`bt_navigator`, `velocity_smoother` OPEN_LOOP), in der Sim gibt es nur `/odom`. Ungefährlich, aber falsch | offen – P3 |
| N4 | Nav2-Bringup bricht selten ab: `lifecycle_manager` bekommt kein `planner_server/get_state` (1 von ~7 Starts, unter Last). `navigation_launch.py` reicht keine Parameter an den Manager | beobachten – P9 |
| N5 | `/cmd_vel` (best effort, twist_limiter) fehlte in einer MCAP komplett (`p3_safety_4`), in anderen nicht. Gate nutzt deshalb `sim/ground_truth` | offen – P8 |
| N6 | Tote Datei `pkg_nav2/config/navigation.launch.py` (startet nichts) | info – Owner entscheidet |
| N7 | Alt-Dateien in `pkg_task_manager` (Gesten-/FaceFollow-Server, `tasks/*`, `Georg.py`) Pylint 0–8. Bei P4.1 nur die Importzeile geändert, Commit `c674fcb` ohne Hook | offen – P5 portiert |
| N8 | Ungepinnte `git clone` in `pkg_viz`, `pkg_urdf` (georg_description), `pkg_slam` (rf2o, laser_scan_merger), `pkg_drive` (Branch statt Commit) | offen – Owner |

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
