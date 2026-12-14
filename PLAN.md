# Plan `sim_vision_arm` – Entwurf

Stand 13.12.2026. Bestandsaufnahme ohne Reparatur. Prioritäten setzt Lenny gegen ein konkretes
Ziel (offen, siehe unten). Alter Plan: `git show 5223453:PLAN.md`.

## Systemkarte

Ampel: 🟢 läuft in Sim und am Roboter · 🟡 läuft nur in Sim oder mit Notlösung · 🔴 blockiert
· ⚪ nicht angesehen.

| Teilsystem | Ziel | Ampel | Größtes Risiko | Nächster Meilenstein |
|---|---|---|---|---|
| Fahren und Karte (drive, slam, nav2, explore, safety) | Wohnung autonom befahren (#9) | 🟡 | Motoren schalten bei autonomer Fahrt ab, Ursache unbewiesen | Ursache am Roboter prüfen (Sam) |
| Wahrnehmung (object_detection, object_memory) | Objekte finden und verorten (#46–#49) | 🔴 | YOLO-Recall 0,14 auf Sim-Bildern | Datensatz zurück (A3), Nachtrainieren |
| Gehirn (task_manager, RAI) | Aufgaben planen und ausführen (#37, #63) | 🟡 | Agent fährt am Roboter nie (keine Freigabe) | Entscheidung feste Missionen vs. RAI |
| Arm und Körper (body_kinematics, pib_model, gestures, pib_bridge) | Greifen und Gesten (#38, #41–#43, #13) | 🟡 | Nichts davon am echten pib geprüft | Pose `fahren` und linker Arm am pib |
| Sprache und Gesicht (speech, face_ui) | Hören, sprechen, zeigen (#8, #35) | ⚪ | unbekannt | ansehen |
| Sim und Auswertung (sim, replay, eval) | Sim beweist, was am Roboter passiert | 🟡 | Gates prüfen nur einen Kreis r = 0,2 m | Echter Umriss + Rauschen (A2) |
| Roboter (Hardware) | Alles läuft auf Georg | 🔴 | Neuer Stand nie am Roboter getestet | Brustkamera montieren (O3) |
| Repo und Team | Sauberer Merge nach `main` | 🟡 | 156 Code-Commits ungeprüft | Review fremder Pakete fertig |

## Gesamtliste

Art: **B** Blocker · **F** fehlende Funktion · **S** Feinschliff · **I** Idee. Blocker zuerst.
Stand: **offen** (noch besprechen) · **beschlossen** (wird umgesetzt, ohne neue Diskussion) · **erledigt** · **entfällt**.

| Nr | Teilsystem | Art | Stand | Was | Quelle |
|---|---|---|---|---|---|
| 1 | Fahren | B | erledigt | Motoren schalteten bei autonomer Fahrt ab (Treiber `edu_robot`: 1 s ohne Twist → INACTIVE). Gelöst seit 03.12. (Sam, `ed7f576`): `twist_limiter` sendet durchgehend mit 20 Hz, auch Nullen; `twist_zero_unautorepeater` hält den ruhenden Joystick aus `twist_mux` heraus, damit Nav2 durchkommt. Am Roboter bestätigen | Treiber-Code, `ed7f576` |
| 2 | Fahren/Gehirn | B | offen | Nav2 fährt nur mit laufendem Taskmanager (Sperre Prio 50; Joystick Prio 100 geht immer) | COMMIT_REVIEW |
| 3 | Fahren/Gehirn | B | beschlossen | `/set_mode` doppelt: Taskmanager (`georg_task_manager_msgs/SetMode`) und Treiber (`edu_robot/SetMode`, Enable-Taste des Joysticks). Läuft der Taskmanager, trifft die Enable-Taste womöglich den falschen Dienst (ungeprüft) → Taskmanager-Dienst `task_manager/set_mode` | Lenny, Treiber-Code |
| 4 | Wahrnehmung | B | offen | YOLO-Recall 0,14 auf Sim-Bildern → Nachtrainieren | Q6 |
| 5 | Wahrnehmung | B | offen | YOLO-Datensatz liegt nirgends mehr (aus git entfernt) | A3, Elena |
| 6 | Sim | B | offen | Sim kollidiert als Kreis, Odometrie ohne Rauschen → Sim-Beweise taugen wenig | A2, O20 |
| 7 | Gehirn | B | offen | Bedienerfreigabe für RAI-Fahrten am Roboter fehlt | N21, I25 |
| 8 | Repo | B | offen | 156 Code-Commits ungeprüft; Merge-Kriterien für `main` offen | COMMIT_REVIEW, I26 |
| 9 | Arm | B | offen | Arm hat keine Kollisionsprüfung (nur Motorgrenzen, `BEHIND_BODY`): kein Check gegen Tisch, Objekte, eigenen Körper, anderen Arm → am Roboter keine IK-Ziele fahren. Wunsch Lenny: cuRobo. Aber GTX 1080 Ti (Pascal, sm_61) zu alt: cuRobo V2 will GPU > Turing, v0.7 Volta+ → Thor oder Ampere-Rechner nötig. Brücke: MoveIt 2 (CPU) hinter derselben Action `arm/move_to_pose` | Lenny 13.12., cuRobo-Doku |
| 10 | Fahren | S | offen | Joystick-Tasten doppelt: `remote_control` überspringt `override_collision_avoidance` (Taste 7, Blinker rechts) und `enable_fleet_drive` (Taste 6, Blinker links) – beide Funktionen sind unbelegt, nicht gefährlich. Brauchen wir sie? | Lenny 13.12., Log `remote_control` |
| 11 | Sim | F | beschlossen | Standard-Sim = Splat-Welt (Lenny 14.12.): `.env.example` `GEORG_MAP=Splat_library.yaml`, `GEORG_CAMERA=splat` (GTX 1080 Ti 188 fps; Tour 5/5, 12.12.). Arena/Molmo + MuJoCo-Kamera bleiben nur als Rückfall (ohne GPU: `GEORG_CAMERA=mujoco`; Prüfskripte). Offen: Splat-Scan einer Wohnung/Arena mit @Home-Orten (Küche, Sofa …), dann Prüfskripte umstellen; Download-Schritt für die `.ply` (36 MB, nicht in git) fehlt | Lenny, P6 |
| 12 | Sim | F | offen | Validator im RAX-Stil für Arenen | Lenny, I12 |
| 13 | Wahrnehmung | F | offen | Erkannte Objekte an RAI geben (Costmap geht schon) | I3, #48, #49 |
| 14 | Wahrnehmung | F | offen | Eigene YOLO-Modelle auf der OAK-D (pib-backend-PR, Lenny schickt) | A1, I27 |
| 15 | Roboter | F | offen | Brustkamera montieren, Treiber in neuem `pkg_camera` (dorthin zieht auch der Sim-`republish` aus `pkg_object_detection`), `GEORG_PERCEPTION=camera` mit echtem Treiber | O3, I23, Lenny 13.12. |
| 16 | Arm | F | offen | Pose `fahren` am pib prüfen (verdeckt Brustkamera?), linker Arm Vorzeichen | O22, O6 |
| 17 | Arm | F | offen | Greifposen und Armplanung (cuRobo offen), IK + RAI gemeinsam testen | I10, I11, #42 |
| 18 | Gehirn | F | offen | RAI richtig nutzen; Steuerweg (Dienste vs. Panel) | I5, I6 |
| 19 | Gehirn | F | offen | Entscheidung: feste Missionen und RAI gleichrangig? Baseline-Vergleich | I24, N26 |
| 20 | Fahren | F | offen | Exploration (P9), Explorer-Wahl mit Kriterien | I9, N27 |
| 21 | Fahren | F | offen | Sensorfusion Rad + Lidar (+ IMU) | I8, #19 |
| 22 | Wahrnehmung | F | offen | Körperhaltung von Personen (nur Analyse) | I22, #44 |
| 23 | Auswertung | F | offen | Video der Läufe statt nur MCAP | I13 |
| 24 | Repo | F | offen | Zentrale README: Überblick fertig (nicht committet), FAQ vor dem Merge hinein | I14 |
| 25 | Arm | F | offen | `pkg_gestures`: die 4 Tests laufen nicht (Import `core` fehlt, danach fehlende Dateien) – §10 | pkg_gestures-Review |
| 26 | Arm/Gehirn | F | beschlossen | Scheitert eine Fahrt an einer Engstelle (Tür zu schmal), bekommt RAI das zurück: Fehlertext mit der aktuellen Breite und ein neues Agent-Werkzeug `arm_pose(name)` (über `pkg_safety`), damit RAI selbst die Arme anlegt | Lenny 13.12. |
| 27 | Arm | F | beschlossen | Sim startet mit den Armen in `fahren` (0,57 m breit), Nav2-Footprint folgt den Armen standardmäßig (`GEORG_ARM_FOOTPRINT=true`), Rand bleibt 0,04 m. P5-Gate noch laufen lassen | Lenny 13.12. |
| 28 | Fahren | S | offen | Doppelte Glättung: `twist_limiter` raus, Nav2-`velocity_smoother` einmal hinter `twist_mux` für alle Quellen. Auf Dauer gewollt (Lenny), erst mit Sam klären; muss wie heute durchgehend senden, sonst schaltet der Treiber nach 1 s die Motoren ab | COMMIT_REVIEW, Lenny 13.12. |
| 29 | Fahren | S | offen | `twist_zero_unautorepeater` ist Teil der Lösung von Nr. 1: `remote_control` sendet sonst ständig Nullen mit Priorität 100 und blockiert Nav2. Behalten oder ersetzen (z. B. `teleop_twist_joy` mit Halte-Taste) | Lenny 13.12., Treiber-Code |
| 30 | Fahren | S | offen | Nav2 bricht Start ab, wenn `map` zu spät kommt | O16 |
| 31 | Fahren | S | erledigt | `twist_limiter` misst den Timeout mit der Node-Uhr; `use_sim_time` im Launch nicht gesetzt, weil der Launch bleibt (Lenny 13.12.) | pkg_drive-Review |
| 32 | Fahren | S | erledigt | `twist_limiter`: Standardwert für `input_timeout_s` im Code 0,3 s wie in der YAML (vorher 2 s); toter Parameter `pause_after_publishing_zero` aus der YAML entfernt | Lenny 13.12. |
| 33 | Fahren | S | erledigt | `edu_robot` (`9dc60cb`) und `edu_robot_control` (`3a0cc4a`) im Dockerfile gepinnt – Stand wie im bisherigen Image | pkg_drive-Review |
| 34 | Fahren | S | erledigt | `pkg_drive`-README auf die Vorlage (§12), Owner Sam | Lenny 13.12. |
| 35 | Fahren | S | entfällt | `pkg_drive` bleibt im alten Aufbau (Launch und YAMLs in `config/`) – fremdes Paket, Lenny 13.12. | pkg_drive-Review |
| 36 | Arm | S | offen | `arm/check_reach` braucht bei Fehlern ~0,5 s | O15 |
| 37 | Arm | S | offen | `pkg_gestures` (Studentencode, 3487 Zeilen): Pylint 3,55, Ordner `modules/` und `utils/`, 5 Dateien über 200 Zeilen – so lassen oder auf die Vorlage? | pkg_gestures-Review |
| 38 | Repo | S | beschlossen | `/georg/examples` → `/examples`; Abnahme: `check_container.bash` grün, `grep -rn '/georg/'` leer | 014, Lenny 11.12. |
| 39 | Repo | S | beschlossen | `pkg_pib_model`, `pkg_sim`, Burr-Übernahmen auf die Vorlage (§5) + pre-commit-Prüfung für Kopf-Stichpunkte und `on_`-Namen | 027/028, Lenny 11.12. |
| 40 | Repo | S | beschlossen | Frageregel für autonome Läufe: eigene Qualitätsfehler eintragen und weiter; wichtige Entscheidung per Push fragen, weiterarbeiten, max. ~30 min warten | 023 |
| 41 | Arm | S | offen | `pib_poses.yaml`: Kommentar „ungeprüft“ prüfen (Posen laut Lenny aus erprobtem Code) | 027 |
| 42 | Repo | S | offen | Owner fehlt in 9 READMEs; Taskmanager sagt `giu` statt Lenny | N15 |
| 43 | Repo | S | offen | Taskmanager verschachtelt; Kopien (`face_follow`, Node-Runner); ungenutzte Tasks | I7, N18, N14 |
| 44 | Repo | S | offen | Pylint-Grenzen hart prüfen (`fail-on`) | N19 |
| 45 | Repo | S | offen | Alter Aufbau `config/*.launch.py` in 7 Paketen (drive, gestures, nav2, sim, slam, task_manager, viz), §4 will `<name>/launch/` – je Paket im Review entscheiden | pkg_drive-Review |
| 46 | Repo | S | offen | `pkg_nav2`-README-Zweck von slam kopiert; `face/emotion` hat keinen Sender; 5 TODOs im Code | Überblick |
| 47 | Repo | S | offen | 8 lokale Commits nicht gepusht | git |
| 48 | Sim | I | offen | `simmj` behalten (Arm-Physik) oder entfernen | A2 |
| 49 | Wahrnehmung | I | offen | Habitat 3 für Personen | O2 |
| 50 | Roboter | I | offen | Jetson Thor – wann? | I26 |
| 51 | Repo | I | offen | KI-Zeilen in alten Commits umschreiben? | I17, O24 |
| 52 | Fahren | I | entfällt | Treiber-Watchdog patchen – nicht nötig, siehe Nr. 1 | Treiber-Code |

## Ziel (Lenny)

Fehlt. Kandidaten aus den Issues: #38 Pick and Place, #37 GPSR, #35 Party Reception,
#36 Doing laundry, #39 Finals. Gegen das gewählte Ziel bleibt jede Zeile drin oder fliegt raus.

## Spielregeln

- Höchstens 3 Zeilen gleichzeitig in Arbeit.
- Einmal pro Woche: Ampeln und Liste neu, erledigte Zeilen streichen.
