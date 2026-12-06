# Plan: Branch `taskmanager_rai`

Arbeitsauftrag für Claude Code. Diese Datei als `docs/rai/PLAN.md` ins Repo legen und Claude Code darauf verweisen.

## Auftrag in einem Satz

Auf Basis von `integrate/pib-backend` (Stand 05.12., `f94bc5d`) einen modularen Stack bauen, in dem **RAI** (RobotecAI) das LLM-Gehirn ist, feste Missionen weiterlaufen und **alles in der Simulation getestet** wird. Arbeite selbstständig Phase für Phase, bis Lenny „Stopp“ sagt.

## Spielregeln

**Selbstständig arbeiten**
- Du musst nicht nachfragen. Entscheide selbst und dokumentiere die Entscheidung (siehe „Nachvollziehbarkeit“).
- Hängst du länger als ca. 30 Minuten an einem Punkt fest, trag ihn in `docs/OPEN_ISSUES.md` ein und mach mit dem nächsten unabhängigen Punkt weiter.
- Bei „Stopp“: den laufenden Schritt sauber committen, `docs/rai/STATUS.md` aktualisieren, aufhören.

**Git**
- Arbeite nur auf `taskmanager_rai`. `main`, `integrate/*` und `pkg_*` nicht anfassen, nicht mergen, kein Force-Push.
- Push nur für `taskmanager_rai`.
- Kleine Commits im Format Conventional Commits: `feat(sim): …`, `refactor(interfaces): …`. Ein Commit = eine nachvollziehbare Änderung an einem Modul.
- Verschieben und Ändern in getrennten Commits. So zeigt `git log --follow` die Herkunft.
- Alten Code erst löschen, wenn der Ersatz im Sim-Test läuft, und auch das in einem eigenen Commit.

**Sicherheit**
- **Nur Simulation.** Nie das Profil `real` starten und nie `ROS_DOMAIN_ID` 0 (Roboter) benutzen.
- Das LLM darf `cmd_vel` nie direkt beschreiben. Bewegung läuft nur über Nav2-Actions.
- Keine Secrets und keine API-Keys ins Repo.

**Testen: Sim ist Pflicht**
- Eine Phase gilt erst als fertig, wenn ihr **Sim-Gate** grün ist. Unit-Tests allein reichen nicht.
- Jeder Sim-Lauf speichert ein Ergebnis (`results/<datum>/<lauf>.json`) und bei Fehlern ein MCAP.
- Läuft etwas nur mit Mocks, steht das ausdrücklich in `STATUS.md`.

**Umgebung**
- Entwicklung und nächtliche Tests laufen auf Lennys Windows-PC: Docker Desktop mit WSL2, GTX 1080 Ti mit 11 GB.
- CUDA-12-Varianten verwenden, denn CUDA 13 unterstützt Pascal nicht mehr.
- Das LLM läuft über Ollama auf dem Host, aus Containern erreichbar über `host.docker.internal:11434`. Startmodell: `qwen3:8b`, per Config austauschbar. Später kommt der Jetson Thor dazu.
- Docs im Repo auf Englisch (Team-Konvention). Nur `docs/rai/STATUS.md` auf Deutsch, für Lenny.

## Modul-Gedanke

Sechs Schichten. Jede Schicht kennt nur die darunter. Jede Fähigkeit hat **genau eine Schnittstelle** und **genau eine aktive Umsetzung**. Ob die Umsetzung aus dem pib-Backend, aus RAI oder aus einem eigenen Paket kommt, ist austauschbar.

```mermaid
flowchart TB
  E[L5 Eval: Szenarien, Metriken, Dashboard] --> B
  B[L3 Gehirn: feste Missionen + RAI-Agent] --> S[L4 Sicherheit: Sperre, Bestätigung, Freigabe]
  B --> I[L0 Schnittstellen pkg_interfaces]
  S --> I
  I --> C[L1 Fähigkeiten: nav2, gestures, pib_bridge, perception, face_ui]
  C --> R[(Roboter / pib-backend)]
  C --> SIM[L2 Sim pkg_sim]
```

| Schicht | Paket(e) | Regel |
|---|---|---|
| L0 Schnittstellen | `pkg_interfaces` | Alle `.action`/`.srv`/`.msg` an einem Ort. Actions für alles, was dauert oder abbrechbar sein muss. Services nur für sofortige Abfragen. |
| L1 Fähigkeiten | `pkg_nav2`, `pkg_gestures`, `pkg_pib_bridge` (Sprache, Audio, Gelenke über pib-backend), `pkg_perception` (neu), `pkg_face_ui`, `pkg_drive`, `pkg_slam` | Kapseln pib-backend-Services hinter L0-Actions. Hardware-Nahes bleibt beim pib-backend. |
| L2 Sim | `pkg_sim` | Liefert dieselben Topics wie der Roboter. Sim-Extras (`sim/reset`, `/sim/set_world`, `sim/ground_truth`) sieht **nur** L5, nie das Gehirn. Muss später gegen Isaac Sim austauschbar sein. |
| L3 Gehirn | `pkg_task_manager` | Zwei Modi: `missions` (feste Abläufe mit If/Wait/Remember wie bisher) und `agent` (RAI). Tools sind dünne Hüllen um L0-Actions. Die Tool-Liste ist der Katalog. |
| L4 Sicherheit | `pkg_safety` (neu) | Lebenszeichen-Sperre in twist_mux, „erst bestätigen, dann bewegen“, Planfreigabe. Unabhängig vom Gehirn. |
| L5 Eval | `pkg_eval` (neu) | Szenarien, Runner, Metriken, Dashboard. |

Jedes Paket bekommt ein README mit vier Abschnitten: **Schnittstelle, Abhängigkeiten, Umsetzung(en), Test**.

## Nachvollziehbarkeit (für Lenny)

Nach jeder Phase:
1. **`docs/rai/CHANGELOG.md`**: Was wurde geändert, warum, wie getestet, wie rückgängig zu machen. Mit Links auf die Commits.
2. **`docs/DECISIONS.md`**: Jede Architekturentscheidung als Eintrag mit Kontext, Optionen, Entscheidung und Folgen.
3. **`docs/rai/STATUS.md`** (Deutsch): Phase, was läuft, was nur mit Mocks läuft, offene Punkte und „Was Lenny prüfen sollte“ mit konkreten Befehlen.
4. **Modulgraph** (Mermaid oben) aktuell halten.
5. **Ein Tag pro fertiger Phase:** `rai-p0`, `rai-p1` … So lässt sich jede Phase mit `git diff rai-p1 rai-p2` ansehen.

## Phasen

Jede Phase hat Ziel, Arbeit und Sim-Gate. Die Reihenfolge ist verbindlich, innerhalb einer Phase darfst du umsortieren.

### P0 Bestandsaufnahme (keine Code-Änderung)
- Branch `taskmanager_rai` von `origin/integrate/pib-backend` anlegen.
- `docs/rai/INVENTORY.md` schreiben:
  - alle Tasks, Missionen und Schnittstellen aus `georg_task_manager` (inkl. `If`, `Wait`, `Remember`, Vision, FaceFollow, Hand, `Listen`/`/record_audio`, `Speak`/`/play_audio_from_speech`)
  - jeweils mit dem Ziel-Modul aus der Tabelle oben
- Vorlagen aus `origin/pkg_task_manager_burr` auflisten, die übernommen werden: `pkg_sim`, `pkg_interfaces`, `pkg_pib_model`, `pkg_pib_bridge`, Mocks, Tests, `docs/*`.
- **Gate:** Doku vollständig. `projectctl` startet den unveränderten Stand im Profil `sim` (oder es ist dokumentiert, warum nicht).

### P1 Sicherheit und Nav2
- Nav2 aus `origin/pkg_nav2` übernehmen, die alte `nav2_bringup`-Config (AMCL, map_server) entfernen.
- Lebenszeichen-Sperre: Der Taskmanager publiziert einen Heartbeat, twist_mux sperrt Nav2 bei Ausfall (`timeout > 0`).
- SIGTERM wie Strg+C behandeln: laufendes Ziel abbrechen.
- `wait_for_action_result`: Timeout beim Abbrechen und erneutes Senden bei verlorener Goal-Antwort (Muster aus `nav2_go`).
- Positionsquelle festlegen: `map_pose` per TF. `Wait(3.0)` durch „warten bis `map_pose` da ist, mit Timeout“ ersetzen.
- **Gate (braucht P2-Sim, deshalb gemeinsam mit P2 abnehmen):** In der Sim
  - fährt Nav2 ein Ziel an
  - stoppt bei `docker stop task_manager` innerhalb von 1 s
  - stoppt bei ausbleibendem Heartbeat

### P2 Simulation reinholen
- Aus dem Burr-Branch übernehmen:
  - `pkg_sim` (sim2d + MuJoCo + Kamera)
  - `georg_sim_msgs`
  - `pkg_pib_model`
  - Welten nach `pkg_slam/maps` (inkl. `Nav_Test`, `Arena`)
- An den aktuellen `sim_mode` und die Drive-Kette (twist_mux/twist_limiter) anpassen.
- Ein gemeinsames Docker-Netzwerk, Trennung über ROS-Domains (Sim ≠ 0).
- Taskmanager aus der `SKIP_PACKAGES`-Liste nehmen. Start einheitlich über `projectctl` mit Profilen `mock`, `sim`, `real`. `MISSION_ID` nicht mehr fest in Compose.
- **Gate:** `projectctl … sim` startet headless. Georg fährt in `Arena` eine Tour über 5 Orte. Ergebnis-JSON und MCAP liegen vor.

### P3 Schnittstellen und Fähigkeiten
- `pkg_interfaces` anlegen, vorhandene Actions dorthin verschieben:
  - Gesten, FaceFollow, `Listen`, Navigation
  - neu dazu: `Speak`, `Detect`, `LocateObject`
- `pkg_pib_bridge` kapselt `/play_audio_from_speech` und `/record_audio` hinter `Speak`/`Listen`.
- Für jede Fähigkeit gibt es eine Sim-Umsetzung oder einen Mock:
  - Sprache als Text-Echo im Log
  - Gesten über Fake-Motoren
  - Erkennung aus den bekannten Objektpositionen der Welt
- Gesten und FaceFollow nach `pkg_gestures` verschieben (eigene Commits fürs Verschieben).
- **Gate:** Ein Testskript ruft jede Action in der Sim einmal auf, inkl. Abbrechen. Alles grün.

### P4 Feste Missionen auf der neuen Struktur
- Die bewährte Task-Schleife aus `integrate` behalten, aber als sauberes Modul (`missions`-Modus), mit `If`/`Wait`/`Remember`.
- Missionen mit String-IDs, Start und Abbruch per Service.
- Portieren: `Nav2_Test`, `Greeting`, `FaceTracking`, `PartyReception`, `DescribeScene`.
- Tests aus dem Burr-Branch übernehmen, soweit sie passen.
- Aufräumen:
  - verschachtelte Altkopie `georg_task_manager/georg_task_manager/georg_task_manager/`
  - `__pycache__`
  - `bt/` und `tasks_bt/`
  - doppelter `greet_action_client`
- **Gate:** Alle portierten Missionen laufen in der Sim durch. Mit eingebautem Fehler (Ziel unerreichbar) greifen die Priority-Regeln korrekt.

### P5 RAI als Gehirn (`agent`-Modus)
- RAI für Jazzy installieren, Version pinnen. Den Installationsweg in `OPERATIONS.md` dokumentieren.
- Agent mit Ollama (`qwen3:8b`).
- Tools: nur dünne Hüllen um L0-Actions (Navigate-to-place, Speak, Listen, Gesture, Detect, LocateObject, Wait).
- `writable`-Erlaubnisliste = genau diese Actions. `cmd_vel` und alle Sim-Extras stehen auf `forbidden`.
- `whoami` für Georg: Fähigkeiten, Orte, Grenzen.
- Jede Bewegung geht durch L4 (Bestätigung bzw. Freigabe, in der Sim automatisch bestätigt, aber protokolliert).
- Tracing optional mit selbst gehostetem Langfuse.
- **Gate:** Drei Anweisungen lösen sich in der Sim:
  - „Fahr zum Tisch und sag, was du siehst“
  - „Begrüß den Gast an der Tür“
  - „Fahr ins Bad“ (absichtlich unerreichbar → sauberer Abbruch mit Meldung)

### P6 Wahrnehmung und semantische Karte
- `pkg_perception`: In der Sim kommen Erkennungen aus der Welt. Am Roboter kommen sie von OAK-YOLO (über das pib-backend). Optional GroundingDINO über `rai_perception` auf Anfrage.
- Erkannte Objekte werden in `map`-Koordinaten in eine Ortsliste eingetragen, die das Gehirn abfragen kann.
- **Gate:** In `Arena` findet Georg auf „Finde die Flasche“ das Objekt, ohne dass ein Ort vorab eingetragen ist.

### P7 Eval-Prüfstand
- Szenario-YAML mit:
  - Anweisung oder Mission
  - Welt, Startpose und Objektpositionen (mit Zufallsstreuung und Seed)
  - eingebaute Fehler (Timeout, unerreichbar, Action-Fehler)
  - Erfolgsbedingung aus `sim/ground_truth`
- Runner: headless, N Wiederholungen, parallel nur wenn der PC es schafft.
- Metriken pro Lauf:
  - Erfolg
  - gültige Pläne (beim 1. Versuch / Korrekturrunden)
  - Fehlerart (Halluzination, unerlaubtes Tool, falsche Reihenfolge)
  - Sicherheitsverletzungen
  - Schritte, Zeit, Fahrstrecke im Vergleich zur Referenz
  - Latenz pro Planungsschritt
- Ergebnisse als JSONL, dazu ein statisches HTML-Dashboard: Erfolgsrate pro Modell, Mission und Commit sowie Trend.
- Nacht-Skript für Windows (Aufgabenplanung): Szenarien abspielen, Dashboard aktualisieren.
- Baseline: `missions`-Modus als Referenz gegen den `agent`-Modus.
- **Gate:** Ein Nachtlauf mit ≥ 5 Szenarien × 10 Wiederholungen erzeugt ein Dashboard.

### P8 Exploration, Costmap, Sensorfusion
- `explore_lite` (m-explore-ros2) oder `frontier_exploration_ros2` übernehmen (Jazzy, Nav2, slam_toolbox). Beide vergleichen, eins auswählen und die Entscheidung dokumentieren.
- `robot_localization` (EKF): Rad-Odom + Lidar-Odom + IMU.
- Gespeicherte SLAM-Karte mit benannten Orten (Lokalisierungsmodus).
- **Gate:** Georg kartiert die unbekannte `Arena` selbstständig, die Costmap füllt sich, danach navigiert er mit der gespeicherten Karte.

### P9 Danach (nur wenn Zeit, sonst als Analyse)
- IK aus dem pib-SDK aktivieren (Import in `pib_control.py` ist auskommentiert), in der Sim testen.
- Dritte Gehirn-Variante zum Vergleich: Das LLM erzeugt einen Behavior Tree (BehaviorTree.CPP), Messung im Prüfstand aus P7.
- Grasp: nur Analyse und Plan, keine Umsetzung.

## Definition of Done (jede Phase)
- [ ] Sim-Gate grün, Ergebnis-JSON abgelegt
- [ ] Unit-Tests grün
- [ ] README der betroffenen Pakete aktuell
- [ ] CHANGELOG, DECISIONS und STATUS aktualisiert
- [ ] Tag `rai-pN` gesetzt
