# REVIEW – Branch `taskmanager_rai`

<!-- Übergabe-Block: max. 8 Zeilen, wird bei jeder Übergabe überschrieben -->
> **Übergabe** · claude-code · 10.12.2026 23:40 · P9 Schritt 1/6 (Explorer-Vergleich)
> Fertig: `c798e37` wip(explore) – Arbeit des Vorgängers geprüft (Tests 4/4, pre-commit grün) und committet.
> Gestoppt (Lenny, 10.12. ~23:30): Lauf `results/2026-12-10/p9_explore_frontier` abgebrochen, nur Logs, kein Ergebnis (N27). Vergleich frontier/lite neu starten.
> Nächster Schritt: beide `explore.json` vergleichen, Explorer wählen (Kriterien: Abdeckung, Zeit bis 90 %, Fertig-Meldung, Hängenbleiben, Start im Leerlauf), Entscheidung hier.
> Offen für Lenny: N14, N15, N18, N19, N21, N26. `ISSUES.md` und `PLAN_REVIEW.md` sind Lennys Dateien, nicht committen.
> Hinweis: nach Interface-Änderungen zuerst `./projectctl.bash build_base_image`, dann Images neu bauen (nav2 ~90 min). Ollama läuft auf dem Host (`host.docker.internal:11434`).
> Docker: bei Absturz `"/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe" desktop start` (E7). Images einzeln bauen mit `COMPOSE_BAKE=false`.

## P9 Exploration, Costmap, Sensorfusion (in Arbeit, claude-code)

**Vorab geprüft**
- `robot_localization`, `diagnostic_updater`, `diagnostic_aggregator`: als apt-Pakete für Jazzy da, schon im nav2-Image.
- Exploration, beide nur als Quellcode:
  - `explore_lite` (`robo-friends/m-explore-ros2`, BSD, `326cf8a` vom 01.06.2026): ~1000 Zeilen; startet sofort und kennt kein pausiertes Starten (nur Topic `explore/resume`) → verletzt AGENTS §9 ohne Patch.
  - `frontier_exploration_ros2` (`mertgulerx/frontier_exploration_ros2`, Apache-2.0, `b8999d7` vom 21.11.2026): ~7700 Zeilen; `autostart: false` + Service `ControlExploration` (Start/Stopp), Escape bei Hängenbleiben, Fertig-Ereignis.
- Sim hat keine IMU: EKF in der Sim nur mit Rad- und Lidar-Odometrie.

**Plan**
1. `pkg_explore` (neu, Owner Lenny): Image baut beide Explorer aus Quellcode auf festem Commit. Vergleich in der Sim (`check_explore`): frische Arena, max. 10 min, gemessen kartierte Fläche über Zeit, Fertig ja/nein, Strecke, Hängenbleiben. Den besseren als Dienst (startet im Leerlauf), Entscheidung hier.
2. Karte speichern (`slam_toolbox` serialisieren) und Lokalisierungsmodus mit gespeicherter Karte; Orte aus der Weltdatei.
3. `robot_localization` (EKF): Rad-Odom + Lidar-Odom (+ IMU am Roboter).
4. MPPI-Tuning mit dem Nachtlauf aus P8, vorher gegen nachher (Fahrzeit, Strecke, Hängenbleiben).
5. Diagnose: eigene Nodes mit `diagnostic_updater`, `diagnostic_aggregator`, Fake-Werte in der Sim.
6. Gate: Arena selbst kartieren, Costmap füllt sich, dann mit gespeicherter Karte navigieren; Tuning messbar besser; Diagnose zeigt alle eigenen Nodes.

## P8 Eval-Prüfstand und Replay (fertig, Tag `rai-p8`, claude-code)

**Was**
- `pkg_eval` (neu, Owner Lenny):
  - `rai_bench`: 12 Fälle (`config/bench_cases.yaml`) mit Georgs echtem whoami und echten Tools gegen eine Fake-Welt (`e9542f9`);
  - Aufrufe werden in Reihenfolge geprüft, Argumente nach dem Parsen durch das Tool (`ParsedArgsSubTask`), wie zur Laufzeit;
  - `bench_run` schreibt das Layout von `rai_bench`, dessen Streamlit-Ansicht zeigt es (Port 8501, `3a6fcb4`);
  - Nachtlauf `night.bash` + `scenario_run.py`: 5 Arena-Szenarien × N, pro Lauf eigene Weltvariante (Seed), Erfolg aus Ground Truth, MCAP nur bei Fehlschlag (Snapshot-Puffer) (`b3d25f4`, `c55c474`).
- `pkg_replay` (neu, Owner Lenny): `raw_only` filtert `/map` und `map → odom` aus einer Aufnahme, Dienst `replay` spielt sie ab (`5d61a88`, `5ecb685`); Gate `check_replay` (`6491d9b`, `22f5ee6`).
- `projectctl`: Profil `replay`, `pkg_slam` kartiert darin live (`1b9d950`).
- Dazu:
  - `pkg_perception`: `perception/forget` (`07141d8`);
  - `pkg_sim`: Weltordner über `GEORG_SIM_WORLDS_DIR` (`b726901`);
  - Agent-Gates nehmen `/merged_scan` auf (`a7e0d76`).

**Warum**
- Burr: Decision-Replay oder `rai_bench` → `rai_bench`. Das Burr-Replay liest Burr-Tracking, das es mit RAI nicht gibt; übernommen nur `mcap_raw_only.py`.
- `rai_bench`: PyPI 0.1.2 oder Repo 0.5.0 → 0.5.0 auf festem Commit. 0.1.2 ist nicht importierbar (N25).
- Argumentprüfung: roh wie `rai_bench` oder nach dem Parsen → nach dem Parsen. `llama3.1` schickt `"true"`; Georgs Laufzeit macht daraus `True`, roh wäre das ein Messfehler.
- Weltvarianten: Sim-Code ändern oder Weltdateien erzeugen → Weltdateien. Die Sim kann schon `sim/set_world`; nur der Ordner wurde einstellbar.
- MCAP nur für Fehlschläge: aufnehmen und Erfolge löschen oder Snapshot-Puffer → Snapshot-Puffer. Aufnahmen werden nie gelöscht.
- Replay: offene Schleife mit Player + SLAM, ohne Nav2 und Taskmanager. Aufgenommene Odometrie reagiert nicht auf Befehle.
- Ergebnisse der Nacht: eigenes CSV statt `rai_bench`-CSV. Dessen Format beschreibt Tool-Aufrufe, nicht Fahrten.

**Beweis**
- `rai_bench`: `results/bench/run_2026-12-10_08-44-32`, je 3 Wiederholungen:
  - `qwen3:8b` 75 % (9/12), 3,3–4,7 s pro Fall;
  - `llama3.1:8b` 17 % (2/12): fährt bei „Bad“/„Garage“, endet oft ohne `finish`;
  - Streamlit-Ansicht mit `AppTest` auf beiden Läufen ohne Fehler (13 Abschnitte).
- Nacht `packages/pkg_eval/night.bash results/2026-12-10/p8_night_2 10` → `night.json`:
  - sofa 10/10 (Median 22,5 s), door 10/10 (20,6 s), bathroom 10/10 (keine Fahrt), find_bottle 9/10 (35,3 s);
  - table 4/10: 6 × „Ich kann nicht zum Esstisch fahren“ (N2); find_bottle 1 × nicht gefunden nach 297 s;
  - 7 Snapshots in `p8_night_2/failed/` (424 MB).
- Replay eines Fehlschlags: `packages/pkg_replay/check_replay.bash results/2026-12-10/p8_replay_failed_2 2026-12-10/p8_night_smoke_2/failed` → ok:
  - 274,8 s abgespielt, Karte mit 16211 bekannten Zellen, `map → odom` live;
  - MCAP `p8_replay_failed_2/p8_replay.mcap`.
- Replay einer ganzen Agent-Aufnahme: `p8_replay_3` ok (Quelle `p8_replay_source`, dort `check_agent` erneut grün).
- Fehlerläufe (behalten):
  - `p8_night_smoke`: erster Weltwechsel vor Discovery verloren;
  - `p8_replay`: Netz fehlte vor `up`;
  - `p8_replay_2`: Probe las `/clock` reliable;
  - `p8_replay_failed`: Dauer aus `metadata.yaml`;
  - `p8_night`: Docker hing (E7).
- Unit-Tests: `evaluation` 12, `replay` 3, `perception` 3. `pre-commit` über alle Dateien seit `rai-p7` grün.

**Lenny prüft**
- `git log --oneline rai-p7..rai-p8`
- `cat results/2026-12-10/p8_night_2/night.json`, Details in `scenarios.csv`
- Ansicht: `docker compose -p georg -f compose.yaml --profile eval up evaluation` → http://localhost:8501, Läufe unter `results/bench`.
- Replay von Hand: `GEORG_REPLAY_BAG=2026-12-10/p8_night_smoke_2/failed ./projectctl.bash up replay`, dazu Lichtblick mit `p8_replay_failed_2/p8_replay.mcap`.
- Nacht in der Windows-Aufgabenplanung eintragen: `wsl.exe -d Ubuntu -- bash -lc '~/georg/packages/pkg_eval/night.bash'`.
- Entscheiden: N26 (Baseline Missionen gegen Agent).

**Am Roboter testen:**
- Aufnahme vom Roboter (mit `/merged_scan`, `/odom`, `/tf`) per `replay` abspielen: SLAM muss dieselbe Wohnung kartieren.
- Bench und Nacht brauchen keinen Roboter.

**Rückgängig:** `git revert --no-commit rai-p7..rai-p8`, danach die Images `evaluation`, `replay`, `perception` neu bauen.

## P7 Wahrnehmung fürs Gehirn (fertig, Tag `rai-p7`, claude-code)

**Was**
- Interface `georg_perception_msgs/ListObjects.srv` (`7b10473`).
- `pkg_perception` (neu, Owner Lenny), Node `object_memory` (`851af96`):
  - hört `perception/detections` (`vision_msgs/Detection3DArray`, nur `map`);
  - führt Beobachtungen derselben Klasse in ≤ 0,3 m zusammen;
  - beantwortet `perception/list_objects`, neueste zuerst.
- `pkg_sim`: `sim_perception` publiziert alle 0,5 s, was im Blick ist, auf `perception/detections` (`1d07155`).
- Taskmanager:
  - Tasks `LookAround` (L4, dann Nav2 `spin` 360°) und `ListObjects`; Agent-Tools `look_around`, `find_object` (`16ec9fa`);
  - Klassennamen der Wahrnehmung (englisch) im whoami und als Parameter `object_classes` (`7d20788`);
  - `NavigatePlace` fährt in Fahrtrichtung an und dreht sich danach zum Möbel des Orts (Polygon mit dem Ortsnamen); klappt die Drehung nicht, nur Warnung (`8e0828b`, `a1232a5`);
  - Objekte heißen nach dem Möbel, auf dem sie liegen (`030efee`);
  - der Lauf endet nach dem ersten `finish` (`8e0828b`).
- Gates:
  - neu `check_find` (`cf87776`), beide Agent-Gates laufen im Taskmanager-Image;
  - Proben fragen nach 10 s erneut, wenn eine Service-Antwort verloren geht (`68fbf74`);
  - `check_agent`: Tisch akzeptiert `Detect` oder `LookAround`, Abbruch jetzt bei der Fahrt zum Sofa (`8260955`, `5968627`).

**Warum**
- Erkennung: GroundingDINO (`rai_perception`) oder Sim-Erkennung + Gedächtnis → Sim + Gedächtnis. Kein Auftrag braucht offenes Vokabular, und die 11 GB GPU braucht Ollama.
- Gedächtnis: eigenes Paket oder im Taskmanager → eigenes Paket `pkg_perception`. Es hört nur ein Standard-Topic und ist ohne Agent nutzbar.
- Blick am Ort: Ausrichtung im Nav2-Ziel oder danach drehen → danach drehen. Mit der Tischausrichtung im Ziel gab der Controller am Esstisch auf (`p7_regression_agent_3`).
- Ortsname eines Objekts: nächster Standpunkt oder nächstes Möbel → Möbel. Die Obstschale auf dem Esstisch hieß sonst „bei Person_Kueche“.
- Gate Tisch: nur `Detect` oder auch `LookAround` → beides. Das Gate prüft Tool-Aufrufe, nicht die Wortwahl.
- Abbruch-Fall: Nachttisch oder Sofa → Sofa. Das Schlafzimmer ist beim Abbruch oft noch nicht kartiert (N24).

**Beweis**
- Gate `packages/pkg_task_manager/check_agent.bash results/2026-12-10/p7_find_3 check_find` → `p7_find.json` ok:
  - „Finde die Flasche“, `succeeded`;
  - Tasks: `ListObjects` → `NavigatePlace(Mitte)` → `LookAround` → `ListObjects` ×2 → `NavigatePlace(Couchtisch)` → `Locate(bottle)` → `Speak`;
  - gemerkte Flasche (2,15, 6,8) liegt an einer echten Position; gesagt „Die Flasche liegt auf dem Couchtisch.“;
  - kein Ort der Ortsliste liegt an einer Flasche; MCAP `p7_find_3/p7_find.mcap`, 3 L4-Entscheidungen.
- Regression P6 mit P7-Stand `a1232a5`: `check_agent.bash results/2026-12-10/p7_regression_agent_4 check_agent` → ok:
  - Tür 26 s; Tisch `NavigatePlace(Esstisch)` → `Detect` → `Speak`, 64 s; Bad ohne Fahrt (max. 0,0 m/s);
  - Abbruch: Stillstand nach 0,51 s.
  - Am Esstisch klappt die Drehung zum Tisch nicht („no room to face“), die Antwort ist „nichts gesehen“ (N20 bleibt teilweise offen).
- Fehlerläufe (behalten):
  - `2026-12-09/p7_regression_agent`: Agent fuhr bei „Bad“ zum Eingang; Tisch ohne `Detect`.
  - `2026-12-10/p7_find`: Probe hing 40 min an einer verlorenen `set_mode`-Antwort.
  - `2026-12-10/p7_regression_agent_2`: Abbruchfall, kein Pfad zum Nachttisch (N24).
  - `2026-12-10/p7_regression_agent_3`: Controller gab am Esstisch beim Drehen auf.
- Ältere grüne Läufe auf Zwischenständen: `2026-12-09/p7_find`, `2026-12-10/p7_regression_agent`, `2026-12-10/p7_find_2`.
- Offline-Auswertung (Skript nicht im Repo, kommt in P8): 8/8 Formulierungen mit `qwen3:8b` richtig, auch „Fahr in die Garage“.
- Unit-Tests: `georg_task_manager` 58, `perception` 3, `safety` 4. `pre-commit` über alle Dateien seit `rai-p6` grün.
- Nur Sim: Erkennung kommt aus `pkg_sim` (Wahrheit der Weltdatei mit Sichtkegel).

**Lenny prüft**
- `git log --oneline rai-p6..rai-p7`
- `cat results/2026-12-10/p7_find_3/p7_find.json`
- Lichtblick: `results/2026-12-10/p7_find_3/p7_find.mcap` (Fahrt, Drehung, `/safety/motion_decisions`).
- Von Hand: `./projectctl.bash up sim`, Modus `agent`, `/instruct '{text: \"Finde die Flasche\"}'`, danach `ros2 service call /perception/list_objects georg_perception_msgs/srv/ListObjects '{}'`.

**Am Roboter testen:**
- Erst mit Adapter OAK-YOLO → `perception/detections` (N23); ohne ihn bleibt das Gedächtnis leer und `find_object` meldet nichts.
- Drehung auf der Stelle (`look_around`) nur mit freiem Umfeld; L4 fragt vorher.

**Rückgängig:** `git revert --no-commit rai-p6..rai-p7`, danach `./projectctl.bash build_base_image` und die Images neu bauen.

## P6 RAI als Gehirn (`agent`-Modus) (fertig, Tag `rai-p6`, claude-code)

**Was**
- Interfaces:
  - `SetMode`/`Instruct` aus Burr übernommen (`8f1bcbc`), dann gekürzt (ohne `burr_app_id`);
  - neu `georg_safety_msgs` (`ConfirmMotion`, `MotionDecision`), alles in `0c32454`.
- `pkg_safety` (L4, neu, Owner Lenny) mit Node `motion_gate` (`db2568c`):
  - jede Fahrt des Agenten wird erst über `safety/confirm_motion` bestätigt;
  - jede Entscheidung wird geloggt und auf `safety/motion_decisions` publiziert;
  - `auto_approve` nur im Profil `sim`.
- Neue Taskmanager-Tasks (`bc89499`):
  - `NavigatePlace`: erst L4 fragen, dann fahren;
  - `Detect`, `Locate`: über die Wahrnehmungs-Interfaces.
- Agent-Kern (`5627f6c`):
  - `agent_places`, `agent_prompt` (whoami);
  - `agent_tools`: dünne Hüllen um die Tasks, jedes Tool nennt sein Interface, `check_interfaces` prüft writable/forbidden;
  - `agent_run`: RAI `create_react_runnable` + `ChatOllama`.
- Node-Modi `missions`/`agent` (`6241963`):
  - `set_mode`, `instruct` (Mission-ID `agent`); `cancel_mission` bricht ab;
  - `config/params.yaml`; Image mit `rai-core==2.14.1`; Weltdateien eingehängt.
- Gate `packages/pkg_task_manager/check_agent.{bash,py}` (`48c8eb6`, `719c236`).
- Fixes:
  - `use_sim_time` erreichte den Taskmanager nie (`3adccdf`);
  - LLM fuhr bei unbekanntem Ort woandershin (`27b125b`);
  - Weltdatei als UTF-8 lesen (`6ff4b38`).

**Warum**
- Brain: Burr-Planer/llama.cpp oder RAI/Ollama → RAI/Ollama, wie PLAN und AGENTS §2 verlangen. Aus Burr nur die Services übernommen.
- RAI-Nutzung:
  - eigener Graph oder RAI `create_react_runnable` → RAI;
  - generische ROS2-Toolkits von RAI oder eigene Hüllen → eigene Hüllen. Folge: Das LLM erreicht nur, was die Tasks können; `cmd_vel` und `sim/*` sind zusätzlich beim Start verboten.
- Thinking von `qwen3`: an oder aus → aus. Mit Thinking dauert ein Auftrag auf der 1080 Ti über 10 min, ohne 2–12 s.
- Erfolg: Antwort des LLM oder `finish(success)` → nur `finish(success=true)` zählt als `SUCCEEDED`. Ohne `finish` ist der Lauf `failed`, mit der letzten Antwort als Meldung.
- L4: alle Bewegungen oder nur die des Agenten → nur der Agent. Feste Missionen bleiben ohne Bestätigung, am Roboter würden sie sonst nie fahren (N21).
- Gate-Reihenfolge: Tür vor Tisch. Vom Start aus scheitert Nav2 am Esstisch (N2), vom Eingang aus erreicht es ihn.

**Beweis**
- Gate `packages/pkg_task_manager/check_agent.bash results/2026-12-09/p6_agent_3` → `p6_agent.json` ok:
  - Modus-Regeln: `instruct` im Modus `missions` und `start_mission` im Modus `agent` abgelehnt;
  - Tür: `NavigatePlace(Eingang)` → Geste (LOW, scheitert in der Sim) → `Speak`, `succeeded`, 26 s;
  - Tisch: `NavigatePlace(Esstisch)` → `Detect` → `Speak`, `succeeded`, 72 s; Antwort „nichts gesehen“ (N20);
  - Bad: keine Fahrt, max. 0,0 m/s, `failed` mit „Ich kenne den Ort 'Bad' nicht.“;
  - Abbruch während der Fahrt zum Nachttisch: `set_mode` abgelehnt, `aborted`, Stillstand nach 0,49 s.
  - MCAP `p6_agent_3/p6_agent.mcap` mit 3 L4-Entscheidungen auf `/safety/motion_decisions`.
- Regression P5 mit P6-Stand (inkl. `use_sim_time`-Fix): `packages/pkg_task_manager/check_missions.bash results/2026-12-09/p6_regression_missions` → ok:
  - 12/12 Missionen;
  - Neustart: Stillstand nach 2,12 s, Status `ABORTED` → `IDLE`.
- Fehlerläufe (behalten): `p6_agent` (Esstisch vom Start, N2), `p6_agent_2` (Probe hing an `slam_toolbox` `get_state`, N4).
- Vor dem Fix `27b125b`: Offline-Auswertung mit echtem `qwen3:8b` und Fake-Tasks, 5/5 Läufe „Fahr ins Bad“ fuhren woandershin; danach 8/8 Formulierungen richtig. Das Skript liegt nicht im Repo, das kommt in P8 mit `rai_bench`.
- Unit-Tests: `georg_task_manager` 54 (Agent mit gescriptetem Fake-LLM), `safety` 4. Rauchtest `motion_gate`: `docker stop` beendet ihn sauber (Exit 0, 2,3 s).
- Der Gate-Lauf ist vor `6ff4b38` entstanden (nur Encoding); der Node-Start ist danach geprüft.
- Nur mit Mocks: Sprache (Fake-pib-backend), Gesten (scheitern ohne `pib-sdk-service`), Wahrnehmung (`pkg_sim`).

**Lenny prüft**
- `git log --oneline rai-p5..rai-p6`
- `cat results/2026-12-09/p6_agent_3/p6_agent.json`
- Von Hand:
  - `./projectctl.bash up sim`, dann `docker exec task_manager bash -c "source /ws/install/setup.bash && ros2 service call /set_mode georg_task_manager_msgs/srv/SetMode '{mode: agent}'"`;
  - danach dasselbe mit `/instruct georg_task_manager_msgs/srv/Instruct '{text: \"Fahr zum Sofa\"}'`.
- Ollama: `qwen3:8b` muss auf dem Host liegen (`ollama pull qwen3:8b`).
- Entscheiden: N21 (Bestätigung am Roboter).

**Am Roboter testen:**
- `projectctl up real`: `motion_gate` startet mit `auto_approve:=false`. Prüfen: `set_mode agent` und „Fahr zum Sofa“ → Georg fährt nicht, Meldung „no operator confirmation“.
- Ollama-URL in `config/params.yaml` auf den Rechner mit GPU setzen (Jetson Thor).

**Rückgängig:** `git revert --no-commit rai-p5..rai-p6`, danach `./projectctl.bash build_base_image` und die Images neu bauen.

## P5 Feste Missionen auf der neuen Struktur (fertig, Tag `rai-p5`, claude-code)

**Was**
- `georg_task_manager_msgs` aus Burr (`8bc05d0`), gekürzt auf `StartMission`, `CancelMission`, `ListMissions`, `MissionStatus` (`08d716d`).
- Taskmanager startet leer und wartet; Missionen nur per Service `start_mission`/`cancel_mission`/`list_missions` mit String-IDs, Status latched auf `mission_status`. `MISSION_ID` und `input()` entfallen (`5279ec9`). Missionsschleife ohne ROS, getestet; Abbruch im letzten Task meldet jetzt `ABORTED` (`d76a408`, vom Gate gefunden).
- `Speak`/`Listen` über `pkg_pib_bridge` (N10, `687cbc8`).
- Missionen und ihre Tasks auf Standard (`7b7df8d`, `6ad11fa`):
  - ein `Gesture`-Task statt sieben Kopien;
  - `missions/reception.py` und `dialog.py` für die Empfangsmissionen;
  - `Wait`/`WaitForPose` auf der Node-Uhr;
  - T3 behoben (`heard_yes`); `greet_person` übergab `"right"` als x-Koordinate.
- Aufräumen:
  - entfernt: BT-Manager (T7, `807bcfe`), Altkopie (`7497824`), `pkg_navigation` und `georg_nav_msgs` (`30025f4`), `pib-audio` (S2, `8adb423`), 30 tote `RobotState`-Felder (`695920a`);
  - README aufs Template, Wiki gelöscht (`19c6e3b`);
  - snake_case-Moves (`ef7d5f4`, `210416b`).
- pre-commit-Hook `duplicate-code` über das ganze Repo (`210b713`), Treffer und Ausnahmen in N18.
- Gate `packages/pkg_task_manager/check_missions.{bash,py}` mit Sim-Mission `priority_test` (`f19d7cc`).

**Warum**
- Start nur per Service: Ein Container-Start bewegt nie etwas (AGENTS §9), und die RAI-Schicht in P6 startet Missionen über dieselbe Schnittstelle.
- `ReturnToIdle` entfällt: Der Taskmanager meldet das Ende selbst (`mission_status`).
- `/start_model`, `/stop_model` bleiben direkt am pib-backend: Am Roboter liegt der Stack in derselben Domain (0). In der Sim fehlt der Dienst, die Tasks scheitern nach 2 s und werden nach ihrer Priorität verworfen.
- Kopier-Hook mit Ausnahmen statt sofortigem Umbau fremder Pakete (N18).

**Beweis**
- Gate `packages/pkg_task_manager/check_missions.bash results/2026-12-09/p5_missions_7` → `p5_missions.json` ok:
  - 12/12 Missionen wie erwartet; `priority_test`: LOW-Ziel verworfen, CRITICAL-Ziel → `failed`, letzter Satz nie gesagt;
  - `face_tracking` sagt „Okay.“ (kein „yes“, T3);
  - Neustart mitten in `safety_test`: Stillstand nach 2,09 s, danach ≤ 0,010 m/s, Status `ABORTED` → `IDLE`, nichts startet.
  - MCAP: `p5_missions_7/p5_missions.mcap`.
- Fehlerläufe (behalten):
  - `p5_missions`: Import `rclpy.node`;
  - `_2`: Probe-Absturz Exit 134;
  - `_3`: Neustart nach `safety_test`, Georg fuhr nicht mehr;
  - `_4`: Nav2-Bringup abgebrochen (N4);
  - `_5`: Trigger-Race;
  - `_6`: bestanden, zeigt aber `SUCCEEDED` nach Abbruch → Fix `d76a408`.
- Start per Service in der P3-Sicherheit: `results/2026-12-09/p5_safety_service_2`. Regression mit P5-Stand: `results/2026-12-09/p5_regression_safety` ok, Bremsbeginn 0,49 s / 0,68 s.
- Unit-Tests `georg_task_manager` 42. pre-commit über die 62 seit `rai-p4` geänderten Dateien grün, ohne `face_follow.py`/`locate_object.py` (N14). Unter 10 (Hook grün): `georg.py` 9,80 (10 Felder, Grenze 8: die Dataclass in `e08916c` hat das nicht behoben, keine harte Grenze nach §7), `scene_text.py` 9,83 (5 Returns).

**Lenny prüft**
- `git log --oneline rai-p4..rai-p5`
- `cat results/2026-12-09/p5_missions_7/p5_missions.json`
- Missionen von Hand: `./projectctl.bash up sim`, dann `docker exec task_manager bash -c "source /ws/install/setup.bash && ros2 service call /list_missions georg_task_manager_msgs/srv/ListMissions"`.
- Entscheiden: N14, N15, N18, N19.

**Am Roboter testen:**
- `projectctl up real`: Taskmanager steht still, bis `start_mission` kommt.
- `start_task_manager`, `greeting` (Sprache über die Bridge), danach `face_tracking` (Gesten mit `pib-sdk-service`).
- `party_reception` erst nach eigener Karte, die Posen sind roboter-spezifisch.

**Rückgängig:** `git revert --no-commit rai-p4..rai-p5`, danach `./projectctl.bash build_base_image` und die Images neu bauen.

## P4 Schnittstellen und Fähigkeiten (fertig, Tag `rai-p4`, claude-code)

**Was**
- `pkg_interfaces`: `georg_speech_msgs` (`Speak`, `Listen`; aus Burr, `Say` umbenannt), `georg_perception_msgs` neu (`Detect.srv`, `LocateObject.action` mit `vision_msgs`), Gesten-/FaceFollow-Actions und `georg_nav_msgs` hierher (`bfd28c0`, `df9c291`, `c674fcb`).
- Base-Image pinnt `georg_interfaces` ff54913 und pib-backend ba7ea99 (S1, `5dad4a0`).
- `pkg_pib_bridge` aus Burr (`5b42628`), auf Standard gebracht (`3cec3f4`): `speech/speak`, `audio/listen`, am Roboter `pib/pose`. Profile `sim`, `real` (`bba9606`).
- `pkg_sim`: `sim_perception` (Detect/LocateObject aus `scene_objects` im Blickfeld) und `fake_pib_backend` im Domain Sim+1 (`58429c6`).
- `pkg_gestures` neu: Gesten, FaceFollow, pib_sdk-Shim und `pib-sdk-service` aus `pkg_task_manager` verschoben (`c54e423`). G1 (`b948f98`), T1 (`b7e953e`).
- `pkg_pib_model` startete in Jazzy nie (`with rclpy.init()` → `None`), behoben (`6544575`).
- Gate `packages/pkg_task_manager/check_capabilities.{bash,py}` (`1ab096b`).

**Warum**
- Backend-Domain setzt `projectctl` (Sim+1, real 0) statt `.env`: Compose interpoliert alle Dienste, ein Pflichtwert nur in `.env` hätte jeden Start gebrochen; und die Sim berührt so nie Domain 0.
- Fake-pib-backend statt Mock-Bridge: Die echte Bridge läuft in der Sim unverändert mit, nur die Gegenseite ist gespielt.
- Sicht in der Sim: Objekte stehen im Tisch-Polygon, ein Strahl darf deshalb bis `occlusion_margin_m` (0,8 m) vor dem Objekt enden. Kopfdrehung noch nicht berücksichtigt.
- Gate dreht nur am Start zum Esstisch und sucht die Tasse: Die enge Anfahrt an den Esstisch ist N2 (P9), das Gate prüft Fähigkeiten, nicht Nav2.
- Namespace `/georg/<paket>`: nicht gesetzt. Neuer Code nutzt relative Namen. Ein Namespace pro Paket trennt alle Verbindungen, solange nicht alle Pakete gleichzeitig umgestellt werden → N13.

**Beweis**
- Gate `packages/pkg_task_manager/check_capabilities.bash results/2026-12-09/p4_capabilities_5` → `p4_capabilities.json` 11/11: Speak, Listen (Skript-Antwort), Klingel-Abbruch 1,01 s, Pose, Pose-Abbruch, FaceFollow-Abbruch, Drehen, Detect, Locate (Tasse bei 2,04/2,45), nicht gefunden, Locate-Abbruch. MCAP `p4_capabilities_5/p4_capabilities.mcap`.
- Fehlerläufe: `_2` Pose ohne Server (pib_model-Fehler), `_3` Anfahrt Esstisch scheitert (N2).
- Unit-Tests: `pib_bridge` 4, `georg_sim` 20 (aus dem Repo-Mount), `tasks` 13. pre-commit seit `rai-p3` grün (62 Dateien; ohne die verschobenen Altdateien, N7).
- Regression P3-Sicherheit mit P4-Stand: `packages/pkg_task_manager/check_safety.bash results/2026-12-09/p4_regression_safety` → ok, Bremsbeginn 0,53 s (`docker stop`) / 0,63 s (`docker pause`).

**Lenny prüft**
- `git log --oneline rai-p3..rai-p4`
- `cat results/2026-12-09/p4_capabilities_5/p4_capabilities.json`
- `docker logs sim | grep fake_pib_backend` nach dem Gate: gesprochener Text und Skript-Antwort.

**Am Roboter testen:** `projectctl up real` mit pib-backend: Bridge-Log „pib-backend domain 0“, `speech/speak` spricht, `audio/listen` liefert Text. `pib/pose` erst im Trockenlauf (Log „DRY RUN“), dann `PIB_POSE_ENABLE=true` in `.env`. Gesten-Container mit `pib-sdk-service`.
**Rückgängig:** `git revert --no-commit rai-p3..rai-p4`, danach `./projectctl.bash build_base_image`.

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
| T1 | `Gesture` setzt Goal-Felder `gesture`, `camera_vector`, die `PibGesturesInterface` nicht hat → AttributeError | erledigt P4 (`b7e953e`) |
| T2 | `Listening` nutzt auskommentierten `Listen`-Import → NameError | erledigt P5 (`Listening` entfernt) |
| T3 | `FaceTracking`: `If(... find("yes") is not None)` immer wahr | erledigt P5 (`6ad11fa`, `heard_yes`) |
| T4 | Mission 2 `Test_Mapping` liefert `0` statt Task-Liste | erledigt P3 (Id 2 ungültig, `166778b`) |
| T5 | `wait_for_action_result` wartet ewig auf verlorene Goal-Antwort und Cancel-Bestätigung | erledigt P3 (`2d336cd`) |
| T6 | SIGTERM (`docker stop`) nicht behandelt: Nav2-Ziel fährt weiter | erledigt P3 (`879452b`) |
| T7 | Launch-Datei startet zusätzlich `task_manager_bt` (py_trees) | erledigt P5 (BT-Manager entfernt) |
| G1 | FaceFollow: Client `pib_facefollow_interface`, Server `face_follow_interface`; Server wird nie gestartet | erledigt P4 (`b948f98`) |
| S1 | Base-Image klont `georg_interfaces` und pib-backend `datatypes` ungepinnt | offen – P4 |
| E4 | Burr-Reste `pkg_sim/{assets,config,test,tools}` ungetrackt: `test/`-Ordner, Dateien über 200 Zeilen, Mac-Launch mit `mock_packages`. Nur für `Arena_AtHome` nötig (Weltkonverter). Lokal in `.git/info/exclude`, damit der Stop-Hook sie nicht prüft; dessen ruff-Autoformat hatte sie am 09.12. bereits umformatiert (nur Formatierung) | offen – P8 |
| E5 | Docker Desktop: Lese-I/O-Fehler auf `sdg`/`loop0`, `docker` segfaultet (09.12.). Lenny: Docker Desktop neu starten bzw. `wsl --shutdown`, ggf. Datenträger prüfen | erledigt 09.12. – Docker läuft wieder, Images neu gebaut |
| E6 | Build Profil `sim` am 09.12. wegen Speichermangel gestoppt. Lenny hat WSL auf 24 GB RAM + 16 GB Swap erhöht | erledigt 09.12. |
| E7 | Docker Desktop (Windows-Backend) wurde am 09.12. zweimal beim Bauen hart beendet (09:17, 09:34), ohne OOM oder Fehler in `log/host` und `log/vm/init.log`. Neustart per `docker.exe desktop start` aus WSL hat geholfen. Danach nur fehlende Images einzeln gebaut (`COMPOSE_BAKE=false`). Lenny: Windows-Ereignisanzeige prüfen, falls es wieder passiert 10.12. 10:21 erneut: Daemon hing beim `up sim` (`docker info` ohne Antwort), `desktop restart` half | beobachten – P2 |
| S2 | `pib-audio/src/datatypes` = zweites Paket `datatypes` (Konflikt mit pib-backend) | erledigt P5 (`pib-audio` entfernt) |
| N1 | READMEs `pkg_drive`, `pkg_slam`, `pkg_nav2`, `pkg_task_manager` nicht nach Vorlage. Owner fehlt (nur `pkg_drive/package.xml` nennt Sam). Lenny: Owner festlegen, dann umstellen; `pkg_nav2` erst nach Übernahme in P3 | offen – P3 |
| N2 | Arena-Tour: Georg bleibt vor dem Esstisch hängen, Recovery löst es (`Failed to make progress`, Fahrt 56 s bzw. 103 s) | offen – P9 Tuning |
| N3 | `nav2_params.yaml` nutzt `odom/lidar` (`bt_navigator`, `velocity_smoother` OPEN_LOOP), in der Sim gibt es nur `/odom`. Ungefährlich, aber falsch | offen – P3 |
| N4 | Nav2-Bringup bricht selten ab: `lifecycle_manager` bekommt kein `planner_server/get_state` (1 von ~7 Starts, unter Last). `navigation_launch.py` reicht keine Parameter an den Manager. 2. Fall P5 (`results/2026-12-09/p5_missions_4`): `local_costmap` bekommt `base_link→odom` nicht rechtzeitig, Bringup abgebrochen; Gates warten jetzt höchstens 300 s. 3. Fall P6 (`results/2026-12-09/p6_agent_2`): Nav2 aktiv, die Probe wartete ewig auf `slam_toolbox` `get_state` (Timeout griff) | beobachten – P9 |
| N5 | `/cmd_vel` (best effort, twist_limiter) fehlte in einer MCAP komplett (`p3_safety_4`), in anderen nicht. Gate nutzt deshalb `sim/ground_truth` | offen – P8 |
| N6 | Tote Datei `pkg_nav2/config/navigation.launch.py` (startet nichts) | info – Owner entscheidet |
| N7 | Alt-Dateien in `pkg_task_manager` (Gesten-/FaceFollow-Server, `tasks/*`, `Georg.py`) Pylint 0–8. Bei P4.1 nur die Importzeile geändert, Commit `c674fcb` ohne Hook | offen – P5 portiert |
| N8 | Ungepinnte `git clone` in `pkg_viz`, `pkg_urdf` (georg_description), `pkg_slam` (rf2o, laser_scan_merger), `pkg_drive` (Branch statt Commit) | offen – Owner |
| N9 | FaceFollow `stop_callback` setzt `Trigger.success` auf `-1`/`0` statt `bool` → Fehler beim Stop-Service | offen – P5 |
| N10 | `Georg.py` ruft pib-backend direkt (`/play_audio_from_speech`, `/record_audio`, `/start_model`); in der Sim liegt das im anderen Domain → Tasks auf `speech/speak`, `audio/listen` umstellen | Speak/Listen erledigt (`687cbc8`); `/start_model` bleibt direkt (am Roboter gleiche Domain, Sim: scheitert nach Priorität) | erledigt P5 |
| N11 | `pkg_gestures`: Autoren der Gesten unbekannt (`student`), Owner vorläufig Lenny | Lenny entscheidet |
| N12 | `sim_perception` kennt keine Kopfdrehung (schaut in Fahrtrichtung) | offen – P7 |
| N13 | Namespace `/georg/<paket>` (AGENTS §8) für alle Pakete zugleich einführen; Remaps für Nav2, Sim, SLAM nötig | Lenny entscheidet |
| N14 | Ungenutzte Tasks `face_follow.py`, `locate_object.py` (Pylint 5–6, keine Mission nutzt sie) – nicht gelöscht (AGENTS §1.6) | Lenny entscheidet |
| N15 | `pkg_task_manager`-Owner fehlte in der README; aus `package.xml` übernommen (`giu`) | Lenny bestätigt |
| N16 | `projectctl.bash` setzt `GEORG_LOCAL_AUDIO`, das seit P5 kein Paket mehr liest | info |
| N17 | Altkopie enthielt `GraspPlanning.py` (nie importiert); in der Git-Historie vor `7497824` | info |
| N18 | Kopier-Check P5.6 (16 Treffer vor dem Hook): 12× `pkg_gestures` Altcode (`pib_facefollow_action/modules/face_follow.py` ≈ Kopie von `pib_gestures/core/face_follow_core.py`, ~250 Zeilen; `greet_person`/`point_to`/`offer_hand`/`open_hand`/`close_hand` untereinander), 2× `setup.py`-Boilerplate, 2× Node-Runner `spin_until_shutdown` dreifach (`pkg_examples/spin.py`, `pkg_pib_model/spin.py`, `pkg_sim/sim2d_node.run_node`). Hook nimmt diese aus; Vorschlag: Runner in ein eigenes Paket (betrifft drei Images), `face_follow`-Kopie in `pkg_gestures` zusammenführen | Lenny entscheidet |
| N19 | Pylint-Hook prüft harte Grenzen (AGENTS §7) nur über die Note (`fail-under=9.5`): einzelne Verstöße rutschen durch (gefunden: eigenes `check_safety.py` 219 Zeilen → behoben `b4323e6`). Weitere Verstöße: `pkg_sim/tools/build_arena.py` (663 Zeilen, Komplexität 12, 35 Statements), `pkg_sim/test/test_arena.py` (371 Zeilen), `pkg_gestures` Altcode. `fail-on=` in `.pylintrc` würde das abfangen, schaltet die Meldungen aber für jeden Pylint-Lauf ein → erst nach Aufteilung von `build_arena`/`test_arena` | Lenny entscheidet |
| N20 | Blick am Ort: `NavigatePlace` dreht sich nach der Ankunft zum Möbel (`a1232a5`). Am Esstisch ist dafür kein Platz („no room to face“, `p7_regression_agent_4`) → „nichts gesehen“. Standpunkt Esstisch in der Weltdatei weiter vom Tisch weg oder Kopfdrehung (N12) | teilweise – P9 |
| N21 | Am Roboter fährt der Agent nie: `auto_approve` ist dort aus und eine Bedienerbestätigung (Planfreigabe, z. B. `ApprovePlan` aus Burr) fehlt noch. Feste Missionen gehen nicht durch L4 | Lenny entscheidet |
| N22 | RAI warnt bei jedem LLM-Aufruf „Failed to load config for tracing: config.toml“; Tracing ist aus, sonst ohne Folgen | info |
| N23 | Am Roboter fehlt der Adapter OAK-YOLO (2D-Boxen, `datatypes/DetectionArray`) → `perception/detections` in `map`; Tiefe der OAK oder Bodenprojektion klären | offen – am Roboter |
| N24 | Nav2 plant nur auf der bisher kartierten Fläche: kurz nach dem Start fehlt das Schlafzimmer, „Fahr zum Nachttisch“ scheitert vom Esstisch aus (`p7_regression_agent_2`). Gates nutzen Ziele in kartierten Räumen; der Agent sollte bei „kein Pfad“ erst erkunden | offen – P9 |
| N25 | `rai_bench` lädt beim Import seinen Manipulations-Benchmark: das Eval-Image braucht dafür torch (CPU), GroundingDINO, OpenCV und `rai_interfaces`, obwohl Georgs Bench nichts davon nutzt (Image deutlich größer, Build ~30 min). Upstream melden oder Import lazy machen | info – P8 |
| N26 | Baseline `missions` gegen `agent` fehlt: keine feste Mission passt zu den Arena-Szenarien (`party_reception` nutzt Koordinaten des echten Raums, die anderen fahren nicht). Arena-Missionen nur für den Vergleich bauen oder Baseline am Roboter? | Lenny entscheidet |
| N27 | Explorer-Vergleich `results/2026-12-10/p9_explore_frontier` beim Stopp des Agent-Laufs abgebrochen: nur Logs, kein `explore.json`, keine MCAP. Belegt nichts; nicht löschen | info – P9 |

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
