# Plan `sim_vision_arm` – Entwurf

Stand 13.12.2026. Bestandsaufnahme ohne Reparatur. Prioritäten setzt Lenny gegen ein konkretes
Ziel (offen, siehe unten). Alter Plan: `git show 5223453:PLAN.md`.

## Systemkarte

Ampel: 🟢 läuft in Sim und am Roboter · 🟡 läuft nur in Sim oder mit Notlösung · 🔴 blockiert
· ⚪ nicht angesehen.

| Teilsystem | Ziel | Ampel | Größtes Risiko | Nächster Meilenstein |
|---|---|---|---|---|
| Fahren und Karte (drive, slam, nav2, explore, safety) | Wohnung autonom befahren (#9) | 🟡 | Motoren schalten bei autonomer Fahrt ab, Ursache unbewiesen | Ursache am Roboter prüfen (Sam) |
| Wahrnehmung (camera_perception, perception, object_detection) | Objekte finden und verorten (#46–#49) | 🔴 | YOLO-Recall 0,14 auf Sim-Bildern | Datensatz zurück (A3), Nachtrainieren |
| Gehirn (task_manager, RAI) | Aufgaben planen und ausführen (#37, #63) | 🟡 | Agent fährt am Roboter nie (keine Freigabe) | Entscheidung feste Missionen vs. RAI |
| Arm und Körper (arm, pib_model, urdf, gestures, pib_bridge) | Greifen und Gesten (#38, #41–#43, #13) | 🟡 | Nichts davon am echten pib geprüft | Pose `fahren` und linker Arm am pib |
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
| 9 | Fahren | B | beschlossen | Doppelbelegung von Joystick-Taste 7 auflösen (Blinker rechts und `override_collision_avoidance`) | Lenny 13.12., Belegung am Logitech per USB ausprobiert (`2d03041`) |
| 10 | Sim | F | offen | Arena austauschbar machen, andere Arena suchen; Splat-Arena (P6) fahrbar, GPU-Test offen | Lenny, P6 |
| 11 | Sim | F | offen | Validator im RAX-Stil für Arenen | Lenny, I12 |
| 12 | Wahrnehmung | F | offen | Erkannte Objekte an RAI geben (Costmap geht schon) | I3, #48, #49 |
| 13 | Wahrnehmung | F | offen | Eigene YOLO-Modelle auf der OAK-D (pib-backend-PR, Lenny schickt) | A1, I27 |
| 14 | Roboter | F | offen | Brustkamera montieren, `GEORG_PERCEPTION=camera` mit echtem Treiber | O3, I23 |
| 15 | Arm | F | offen | Pose `fahren` am pib prüfen (verdeckt Brustkamera?), linker Arm Vorzeichen | O22, O6 |
| 16 | Arm | F | offen | Greifposen und Armplanung (cuRobo offen), IK + RAI gemeinsam testen | I10, I11, #42 |
| 17 | Gehirn | F | offen | RAI richtig nutzen; Steuerweg (Dienste vs. Panel) | I5, I6 |
| 18 | Gehirn | F | offen | Entscheidung: feste Missionen und RAI gleichrangig? Baseline-Vergleich | I24, N26 |
| 19 | Fahren | F | offen | Exploration (P9), Explorer-Wahl mit Kriterien | I9, N27 |
| 20 | Fahren | F | offen | Sensorfusion Rad + Lidar (+ IMU) | I8, #19 |
| 21 | Wahrnehmung | F | offen | Körperhaltung von Personen (nur Analyse) | I22, #44 |
| 22 | Auswertung | F | offen | Video der Läufe statt nur MCAP | I13 |
| 23 | Repo | F | offen | Zentrale README: Überblick fertig (nicht committet), FAQ vor dem Merge hinein | I14 |
| 24 | Fahren | S | offen | Doppelte Glättung: `twist_limiter` raus, Nav2-`velocity_smoother` einmal hinter `twist_mux` für alle Quellen. Auf Dauer gewollt (Lenny), erst mit Sam klären; muss wie heute durchgehend senden, sonst schaltet der Treiber nach 1 s die Motoren ab | COMMIT_REVIEW, Lenny 13.12. |
| 25 | Fahren | S | offen | `twist_zero_unautorepeater` ist Teil der Lösung von Nr. 1: `remote_control` sendet sonst ständig Nullen mit Priorität 100 und blockiert Nav2. Behalten oder ersetzen (z. B. `teleop_twist_joy` mit Halte-Taste) | Lenny 13.12., Treiber-Code |
| 26 | Fahren | S | offen | Nav2 bricht Start ab, wenn `map` zu spät kommt | O16 |
| 27 | Fahren | S | offen | `twist_limiter` misst den Timeout jetzt mit der Node-Uhr (erledigt); `use_sim_time` im Launch fehlt noch – `drive.launch.py` hat Pylint 6,67, erst auf die Vorlage | pkg_drive-Review |
| 28 | Fahren | S | erledigt | `twist_limiter`: kein Standardwert mehr für `input_timeout_s` (nur YAML, 0,3 s); toter Parameter `pause_after_publishing_zero` aus der YAML entfernt | Lenny 13.12. |
| 29 | Fahren | S | erledigt | `edu_robot` (`9dc60cb`) und `edu_robot_control` (`3a0cc4a`) im Dockerfile gepinnt – Stand wie im bisherigen Image | pkg_drive-Review |
| 30 | Fahren | S | erledigt | `pkg_drive`-README auf die Vorlage (§12), Owner Sam | Lenny 13.12. |
| 31 | Fahren | S | offen | `pkg_drive` nicht im Aufbau aus §4: Launch und 5 YAMLs in `config/` (als Volume gemountet) statt `drive/launch/` und `config/params.yaml`; zwei C++-Knoten ohne Tests. Umbau zusammen mit Nr. 24 (velocity_smoother), Sams OK nötig (§1.6) | pkg_drive-Review |
| 32 | Arm | S | offen | `arm/check_reach` braucht bei Fehlern ~0,5 s | O15 |
| 33 | Repo | S | beschlossen | `/georg/examples` → `/examples`; Abnahme: `check_container.bash` grün, `grep -rn '/georg/'` leer | 014, Lenny 11.12. |
| 34 | Repo | S | beschlossen | `pkg_pib_model`, `pkg_sim`, Burr-Übernahmen auf die Vorlage (§5) + pre-commit-Prüfung für Kopf-Stichpunkte und `on_`-Namen | 027/028, Lenny 11.12. |
| 35 | Repo | S | beschlossen | Frageregel für autonome Läufe: eigene Qualitätsfehler eintragen und weiter; wichtige Entscheidung per Push fragen, weiterarbeiten, max. ~30 min warten | 023 |
| 36 | Arm | S | offen | `pib_poses.yaml`: Kommentar „ungeprüft“ prüfen (Posen laut Lenny aus erprobtem Code) | 027 |
| 37 | Repo | S | offen | Owner fehlt in 9 READMEs; Taskmanager sagt `giu` statt Lenny | N15 |
| 38 | Repo | S | offen | Taskmanager verschachtelt; Kopien (`face_follow`, Node-Runner); ungenutzte Tasks | I7, N18, N14 |
| 39 | Repo | S | offen | Pylint-Grenzen hart prüfen (`fail-on`) | N19 |
| 40 | Repo | S | offen | Alter Aufbau `config/*.launch.py` in 7 Paketen (drive, gestures, nav2, sim, slam, task_manager, viz), §4 will `<name>/launch/` – je Paket im Review entscheiden | pkg_drive-Review |
| 41 | Repo | S | offen | `pkg_nav2`-README-Zweck von slam kopiert; `face/emotion` hat keinen Sender; 5 TODOs im Code | Überblick |
| 42 | Repo | S | offen | 8 lokale Commits nicht gepusht | git |
| 43 | Sim | I | offen | `simmj` behalten (Arm-Physik) oder entfernen | A2 |
| 44 | Wahrnehmung | I | offen | Habitat 3 für Personen | O2 |
| 45 | Roboter | I | offen | Jetson Thor – wann? | I26 |
| 46 | Repo | I | offen | KI-Zeilen in alten Commits umschreiben? | I17, O24 |
| 47 | Fahren | I | entfällt | Treiber-Watchdog patchen – nicht nötig, siehe Nr. 1 | Treiber-Code |

## Ziel (Lenny)

Fehlt. Kandidaten aus den Issues: #38 Pick and Place, #37 GPSR, #35 Party Reception,
#36 Doing laundry, #39 Finals. Gegen das gewählte Ziel bleibt jede Zeile drin oder fliegt raus.

## Spielregeln

- Höchstens 3 Zeilen gleichzeitig in Arbeit.
- Einmal pro Woche: Ampeln und Liste neu, erledigte Zeilen streichen.
