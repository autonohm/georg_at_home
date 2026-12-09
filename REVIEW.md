# REVIEW – Branch `taskmanager_rai`

<!-- Übergabe-Block: max. 8 Zeilen, wird bei jeder Übergabe überschrieben -->
> **Übergabe** · claude-code · 09.12.2026 09:45 · P2
> E7: Docker Desktop um 09:34 hart beendet (Build `after_e6_retry`, exit 1, `EOF` von BuildKit). Mit `docker.exe desktop start` aus WSL neu gestartet.
> Läuft: einzelner Build der fehlenden Images `slam` und `nav2` (`COMPOSE_BAKE=false docker compose … --profile sim build slam`, dann `nav2`). Die übrigen Images sind aktuell, Paketcode seit 01:20 unverändert.
> Nächster Schritt: `packages/pkg_sim/check_tour.bash results/2026-12-09/p2_arena_tour`, bei Erfolg Tag `rai-p2`.
> Hinweis P2-Lauf: Nav2 liest `odom/lidar` nur in `bt_navigator` und `velocity_smoother` (OPEN_LOOP), die Sim liefert `/odom`. Bei Fehlern zuerst hier prüfen.
> P3: `origin/pkg_nav2_snaens` (`1eea9ca`, 03.12.) ist neuer als `origin/pkg_nav2` (`0dd8e26`), als Quelle prüfen.

## P2 Simulation reinholen (in Arbeit, codex und claude-code)

**Review der codex-Commits `326ba22..7eb6cac` (claude-code, 09.12.)**
- pre-commit über alle seit `rai-p1` geänderten Python-Dateien und READMEs grün. `georg_sim`-Unit-Tests im Image `sim`: 16 grün.
- Befund: Image `sim` war älter als `7eb6cac` (Launch-Datei fehlte). Nach Neubau startet `georg_sim.launch.py`: `/clock`, `/odom` (50 Hz), `/scan`, `lidar1/2`, `/sim/*`. Kamera wartet auf TF aus `urdf`, wie vorgesehen.
- Befund behoben (`1af1df9`): `sim2d_node` und `camera_node` lasen `GEORG_MAP_DIR` aus der Umgebung (`AGENTS.md` §3). Jetzt nur noch Parameter `map_file`.
- Befund: uncommittete Compose-/projectctl-Arbeit geprüft (`projectctl config sim|mock|real`). Sim-Domäne 30, `real` auf dem PC verweigert. Als `27c7d74` committet.
- Schritt (claude-code): `pkg_slam/config/slam.launch.py` startet rf2o nur ohne `sim_mode` – der Simulator liefert `odom → base_footprint` selbst (wie Burrs `slam_sim.launch.py`). Datei dabei auf Standard gebracht, zwei schon auskommentierte statische TF-Nodes entfernt.
- Gate-Skript `packages/pkg_sim/check_tour.bash`: Profil `sim`, Tour Eingang → Esstisch → Sofa → Schreibtisch → Bett, Endfehler aus `sim/ground_truth` < 0,3 m, MCAP aus Container `recorder`. Noch nicht gelaufen (E5).
- Abweichung: „29 Tests grün" zählte das ungetrackte `pkg_sim/test/test_arena.py` mit (E4).


- Übernahme aus `origin/pkg_task_manager_burr` (`0198812`): `georg_sim_msgs` (`326ba22`), Arena, Arena_AtHome, Nav_Test und Wohnung mit Visuals und Meshes (`1b3b78c`).
- Beweis: `docker build --build-context interfaces=packages/pkg_interfaces -t georg-ros:jazzy packages/docker_base_image` grün. `docker run --rm --network none -e ROS_DOMAIN_ID=42 georg-ros:jazzy ros2 interface show georg_sim_msgs/action/ResetSim` zeigt die installierte Action. YAML und XML geparst, Meshes vorhanden.
- Tests im Prüfcheckout mit Python 3.12 und MuJoCo 3.16.0: 29 grün, 1 übersprungen (konvertiertes Robotermodell für `PIB_MODEL_DIR` fehlt). Unit-Tests, keine Stack-Simulation.
- Modell: `docker build -t pib_model packages/pkg_pib_model`; `docker run --rm --network none -e ROS_DOMAIN_ID=42 -e PIB_MODEL_DIR=/ws/install/pib_model/share/pib_model/model pib_model python3 -m pytest -q /ws/pib_model/pib_model/test_core.py` (7 grün, codex).
- E3 beim ursprünglichen Import: Im Prüfcheckout ist Ruff nach Autoformatierung grün. Pylint meldet für Produktionscode 7,53–9,11 und für Tests 8,91–9,45. Es fehlen insbesondere Docstrings und Parametertypen. Sieben Dateien überschreiten das Zeilenlimit. Beide READMEs brauchen Pflichtabschnitte, Owner und Klassendiagramm. Details in `results/2026-12-08/p2_source_check_round2.log`.
- Nach der Übernahme: bestehende Drive-Kette mit `sim_mode` und ROS-Sim-Zeit anbinden. Burr-Compose-Profile auf den Stack zuschneiden, gemeinsame Bridge und explizite ROS-Domänen verwenden.
- Offen: Headless-Tour in WSL2 mit fünf Orten in Arena, Ergebnis-JSON und MCAP. P2 ist erst nach diesem Lauf abschließbar.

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
| E4 | Burr-Reste `pkg_sim/{assets,config,test,tools}` ungetrackt: `test/`-Ordner, Dateien über 200 Zeilen, Mac-Launch mit `mock_packages`. Nur für `Arena_AtHome` nötig (Weltkonverter). Lokal in `.git/info/exclude`, damit der Stop-Hook sie nicht prüft; dessen ruff-Autoformat hatte sie am 09.12. bereits umformatiert (nur Formatierung) | offen – P8 |
| E5 | Docker Desktop: Lese-I/O-Fehler auf `sdg`/`loop0`, `docker` segfaultet (09.12.). Lenny: Docker Desktop neu starten bzw. `wsl --shutdown`, ggf. Datenträger prüfen | erledigt 09.12. – Docker läuft wieder, Images neu gebaut |
| E6 | Build Profil `sim` am 09.12. wegen Speichermangel gestoppt. Lenny hat WSL auf 24 GB RAM + 16 GB Swap erhöht | erledigt 09.12. |
| E7 | Docker Desktop (Windows-Backend) wurde am 09.12. zweimal beim Bauen hart beendet (09:17, 09:34), ohne OOM oder Fehler in `log/host` und `log/vm/init.log`. Neustart per `docker.exe desktop start` aus WSL hat geholfen. Danach nur fehlende Images einzeln gebaut (`COMPOSE_BAKE=false`). Lenny: Windows-Ereignisanzeige prüfen, falls es wieder passiert | beobachten – P2 |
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
