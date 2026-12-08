# Plan: Branch `taskmanager_rai`

Arbeitsauftrag für Claude Code und Codex. Liegt nur auf diesem Branch im Wurzelordner und wird
vor dem Merge gelöscht. **Wie** Code aussieht, regelt `AGENTS.md` – dieser Plan regelt nur,
**was** in welcher Reihenfolge passiert.

## Auftrag in einem Satz

Auf Basis von `integrate/pib-backend` (Stand 05.12., `f94bc5d`) einen modularen Stack bauen, in
dem **RAI** (RobotecAI) das LLM-Gehirn ist, feste Missionen weiterlaufen und **alles in der
Simulation bewiesen** wird. Arbeite selbstständig Phase für Phase, bis Lenny „Stopp" sagt.

## Spielregeln

**Vorrang:** Sicherheitsregeln (unten) > `AGENTS.md` > dieser Plan.

**Durcharbeiten**
- Beende deine Runde nie, solange im Plan offene Schritte sind. Nach jedem fertigen Schritt: committen, Übergabe-Block aktualisieren, `git push -u origin taskmanager_rai`, sofort den nächsten Schritt beginnen.
- Zwei-Runden- oder 30-Minuten-Regel heißt: unter „Offene Punkte" in REVIEW.md eintragen und mit dem nächsten unabhängigen Schritt weitermachen. Nie deswegen anhalten.
- Eine Abschlusszusammenfassung gibt es nur bei „Stopp" von Lenny oder wenn alle Phasen fertig sind. Verlangt ein Start- oder Übergabe-Prompt eine Zusammenfassung „before finishing", ist das keine Aufforderung aufzuhören.

**Staffellauf: Claude Code und Codex im Wechsel**

Hauptarbeiter ist Claude Code. Sind seine Tokens aufgebraucht, übernimmt Codex, bis Claude wieder
verfügbar ist – und umgekehrt. Den Wechsel startet ein Relay-Programm, das Lenny einrichtet;
die Regeln hier sorgen dafür, dass jeder Wechsel ohne Verlust klappt.

- **Nie zwei Agents gleichzeitig** auf diesem Branch.
- **Übergabe-Block** ganz oben in `REVIEW.md`, max. 8 Zeilen, wird jedes Mal überschrieben:
  Agent, Zeit, Phase und Schritt, was gerade fertig ist, nächster Schritt, offene Annahmen.
- **Übergabe nach jedem Commit aktualisieren, nicht erst am Ende** – das Token-Limit kommt
  ohne Vorwarnung. Deshalb spätestens alle ~15 Minuten Arbeit committen.
- **Start jeder Sitzung:** `AGENTS.md`, `PLAN.md` und den Übergabe-Block lesen, `git status`
  prüfen. Uncommittete Änderungen des Vorgängers nie verwerfen: prüfen, Sinnvolles als
  `wip(<paket>): …` committen und im Übergabe-Block nennen. Dann am nächsten Schritt weitermachen.

**Vor jeder Phase: erst schauen, was es schon gibt**
- `git fetch --all` und alle Branches durchsehen (`pkg_*`, `integrate/*`,
  `pkg_task_manager_burr`). Gibt es dort schon etwas zu den Aufgaben der Phase: übernehmen
  (eigener Verschiebe-Commit) statt neu bauen. In `REVIEW.md` Branch und Commit nennen.
- Prüfen, ob es neuere Versionen der genutzten Pakete gibt (RAI, `rai_bench`, Nav2-Config …).
  Aktualisieren nur bewusst: eigener Commit, in der Sim getestet.
- Dann superpowers `writing-plans`. Vor jedem „fertig": `verification-before-completion`.

**Selbstständig arbeiten**
- Nicht nachfragen. Entscheide selbst und halte die Entscheidung in `REVIEW.md` fest.
- Fertige Pakete vor eigenem Code (`AGENTS.md` §2). Ist unklar, welches Paket passt: das
  etablierte aus der Tabelle nehmen und die Entscheidung in `REVIEW.md` begründen.
- Hängst du länger als ca. 30 Minuten an einem Punkt: unter „Offene Punkte" eintragen, mit dem
  nächsten unabhängigen Punkt weitermachen.
- Bei „Stopp": laufenden Schritt sauber committen, `REVIEW.md` aktualisieren, aufhören.

**Git**
- Nur auf `taskmanager_rai`. `main`, `integrate/*` und `pkg_*` nicht anfassen, nicht mergen,
  kein Force-Push. Push nur als `git push -u origin taskmanager_rai`.
- Kleine Commits, Conventional Commits (`feat(sim): …`). Ein Commit = eine Änderung an einem Modul.
- Verschieben und Ändern in getrennten Commits. Alten Code erst löschen, wenn der Ersatz in der
  Sim läuft – in einem eigenen Commit.

**Sicherheit**
- **Nur Simulation.** Nie das Profil `real` starten, nie `ROS_DOMAIN_ID` 0 (Roboter).
- Das LLM beschreibt `cmd_vel` nie direkt. Bewegung nur über Nav2-Actions.
- Keine Secrets und keine API-Keys ins Repo.

**Beweis statt Behauptung** (`AGENTS.md` §10)
- Eine Phase ist erst fertig, wenn ihr **Sim-Gate** grün ist. Unit-Tests allein reichen nicht.
- Jeder Gate-Lauf schreibt `results/<datum>/<was>.json`. Ein MCAP nur für den Lauf, der das Gate
  beweist, und für Läufe, die einen Fehler zeigen. Nie Aufnahmen löschen oder überschreiben.
- Was nur mit Mocks läuft, steht ausdrücklich in `REVIEW.md`.

**Umgebung**
- Entwicklung und Nachtläufe: Lennys Windows-PC, Docker Desktop mit WSL2, GTX 1080 Ti (11 GB).
  CUDA-12-Varianten (CUDA 13 unterstützt Pascal nicht mehr).
- LLM über Ollama auf dem Host, aus Containern über `host.docker.internal:11434`. Startmodell
  `qwen3:8b`, per Config austauschbar. Später der Jetson Thor.
- Sprache: Code, Docstrings, READMEs, `AGENTS.md` auf Englisch. `PLAN.md` und `REVIEW.md` Deutsch.
- Owner neuer Pakete aus diesem Branch: Lenny. Owner bestehender Pakete nicht ändern.

## Nachvollziehbarkeit: keine Doku-Dateien, sondern drei Dinge

1. **`REVIEW.md`** (Wurzelordner, Deutsch, nur dieser Branch). Oben der Übergabe-Block
   (siehe Staffellauf), darunter pro Phase ein Abschnitt, nur Stichpunkte, max. ~30 Zeilen.
   Jeder Eintrag nennt den Agent; Commits tragen die Zeile `Agent: claude-code` bzw.
   `Agent: codex` am Ende der Nachricht. Pro Phase:
   - **Was** geändert wurde (Pakete, wichtigste Dateien)
   - **Warum** – Entscheidungen als „Optionen → Entscheidung → Folgen", je eine Zeile
   - **Beweis** – Gate-Befehl, Ergebnis-JSON, MCAP-Pfad; was nur mit Mocks läuft
   - **Lenny prüft** – max. 5 konkrete Befehle
   - **Am Roboter testen** – was Lenny am echten Georg prüfen soll, mit fertiger Konfiguration.
     Der Agent bereitet das vor, startet `real` aber nie selbst.
   - **Rückgängig** – welcher Tag/Commit
   - **Offene Punkte** – ID (E/T/G/V/N/S + Nummer), Status, Phase
2. **Annotierter Tag pro Phase:** `git tag -a rai-pN -m "<Kurzfassung>"`. Diff: `git diff rai-p2 rai-p3`.
3. **Commit-Verlauf** = Changelog.

Kein `CHANGELOG.md`, `DECISIONS.md`, `STATUS.md`, `OPEN_ISSUES.md`, `OPERATIONS.md`,
`INVENTORY.md`, kein `docs/`. Lenny überträgt offene Punkte bei Bedarf als Issues ins Board.

## Modul-Gedanke

Sechs Schichten. Jede kennt nur die darunter. Jede Fähigkeit hat **genau eine Schnittstelle** und
**genau eine aktive Umsetzung** – ob aus dem pib-Backend, aus RAI oder einem eigenen Paket.

```mermaid
flowchart TB
  E[L5 Eval: Szenarien, Metriken, rai_bench] --> B
  B[L3 Gehirn: feste Missionen + RAI-Agent] --> S[L4 Sicherheit: Sperre, Bestätigung, Freigabe]
  B --> I[L0 Schnittstellen pkg_interfaces]
  S --> I
  I --> C[L1 Fähigkeiten: nav2, gestures, pib_bridge, perception, face_ui]
  C --> R[(Roboter / pib-backend)]
  C --> SIM[L2 Sim pkg_sim]
```

| Schicht | Paket(e) | Regel |
|---|---|---|
| L0 Schnittstellen | `pkg_interfaces` | **Alle** `.action`/`.srv`/`.msg`. Actions für alles, was dauert oder abbrechbar ist. |
| L1 Fähigkeiten | `pkg_nav2`, `pkg_gestures`, `pkg_pib_bridge`, `pkg_perception` (neu), `pkg_face_ui`, `pkg_drive`, `pkg_slam` | Kapseln pib-backend-Services hinter L0-Actions. Hardwarenahes bleibt beim pib-backend. |
| L2 Sim | `pkg_sim` | Dieselben Topics wie der Roboter. Sim-Extras (`sim/reset`, `/sim/set_world`, `sim/ground_truth`) sieht **nur** L5. Später gegen Isaac Sim austauschbar. |
| L3 Gehirn | `pkg_task_manager` | Modi `missions` (feste Abläufe mit If/Wait/Remember) und `agent` (RAI). Tools sind dünne Hüllen um L0-Actions. |
| L4 Sicherheit | `pkg_safety` (neu) | Lebenszeichen-Sperre in twist_mux, „erst bestätigen, dann bewegen", Planfreigabe. Unabhängig vom Gehirn. |
| L5 Eval | `pkg_eval` (neu) | Sim-Szenarien und Runner; LLM-Planung über `rai_bench`; Auswertung in dessen Streamlit-Ansicht. |

## Phasen

Reihenfolge verbindlich, innerhalb einer Phase darfst du umsortieren.

### P0 Bestandsaufnahme – ✅ erledigt (Tag `rai-p0`)

Inventar, Entscheidungen D1/D2 und offene Punkte liegen als `docs/rai/*` und `docs/*.md` vor.
**Der alte Plan `docs/rai/PLAN.md` ist durch diese Datei ersetzt und gilt nicht mehr.** Die
Phasennummern in den übrigen `docs/`-Dateien beziehen sich noch auf ihn – Zuordnung in P1.

### P1 Standards einziehen

- Das Standard-Paket liegt als Ordner `georg-code-standards/` im Wurzelordner. Seine Dateien an
  ihren Platz im Wurzelordner verschieben: `AGENTS.md`, `CLAUDE.md`, `.pylintrc`, `ruff.toml`,
  `.pre-commit-config.yaml`, `.claude/settings.json`, `.codex/hooks.json`, `scripts/`,
  `templates/`. Die `.gitignore` mit der vorhandenen **zusammenführen**, nicht ersetzen.
  Danach den Ordner `georg-code-standards/` löschen. `pre-commit install` ausführen.
- Doku zusammenführen: `STATUS.md`, `DECISIONS.md`, `OPEN_ISSUES.md` als Abschnitt P0 in
  `REVIEW.md`; `INVENTORY.md` auf das Nötige kürzen und als Abschnitt „Inventar" ans Ende.
  `docs/` löschen.
- Alte Phasennummern in den offenen Punkten umschreiben: alt P1 → P3, P2 → P2, P3 → P4,
  P4 → P5, P5 → P6, P6 → P7, P7 → P8, P8 → P9, P9 → P10.
- **`pkg_examples` zum Vorbild-Paket machen** (Freigabe liegt vor): ein Topic-Beispiel aus
  `templates/` und das Action-Beispiel nach Standard (Cancel funktioniert, eindeutige Node-Namen,
  sauberes Beenden, Interface in `pkg_interfaces`). README nach Vorlage, Diagramm generiert.
- Andere bestehende Pakete **nicht** umbauen – sie folgen dem Standard erst, wenn eine spätere
  Phase sie ohnehin anfasst.
- **Gate:** `pre-commit run --files <alle in diesem Branch neuen/geänderten Dateien>` grün.
  `pkg_examples` läuft in einem ROS-Container (Topic- und Action-Beispiel inkl. Abbrechen).
  Stop-Hook in Claude Code einmal ausgelöst; für Codex steht in „Lenny prüft", wie er den Hook
  per `/hooks` freigibt.

### P2 Simulation reinholen – erster Lauf auf dem Windows-PC

- Aus dem Burr-Branch übernehmen: `pkg_sim` (sim2d + MuJoCo + Kamera), `georg_sim_msgs`
  (nach `pkg_interfaces`), `pkg_pib_model`, Welten nach `pkg_slam/maps` (inkl. `Nav_Test`, `Arena`).
- An `sim_mode` und die Drive-Kette (twist_mux/twist_limiter) anpassen. `use_sim_time` überall
  durchreichen.
- Docker nach `AGENTS.md` §9: ein gemeinsames Netzwerk, `ROS_DOMAIN_ID` pro Profil ausdrücklich
  (Sim ≠ 0), `stop_signal: SIGINT` + `stop_grace_period` in jeder Compose-Datei,
  `.env.example` statt fester Werte, Taskmanager aus `SKIP_PACKAGES`.
- Start über `projectctl` mit Profilen `mock`, `sim`, `real`. `MISSION_ID` nicht mehr in Compose.
- **Gate (auf dem Windows-PC):** `projectctl … sim` startet headless. Georg fährt in `Arena`
  eine Tour über 5 Orte. Ergebnis-JSON und MCAP liegen vor.

### P3 Sicherheit und Nav2

- Nav2 aus `origin/pkg_nav2` übernehmen, alte `nav2_bringup`-Config (AMCL, map_server) entfernen.
- Lebenszeichen-Sperre: Taskmanager publiziert Heartbeat, twist_mux sperrt Nav2 bei Ausfall.
- SIGTERM/SIGINT: laufendes Ziel abbrechen und Stopp senden (T6).
- `wait_for_action_result`: Timeout beim Abbrechen, erneutes Senden bei verlorener Goal-Antwort (T5).
- Positionsquelle `map_pose` per TF; `Wait(3.0)` durch „warten bis `map_pose` da ist" ersetzen.
- **Gate:** In der Sim fährt Nav2 ein Ziel an, stoppt bei `docker stop task_manager` innerhalb
  von 1 s und bei ausbleibendem Heartbeat.

### P4 Schnittstellen und Fähigkeiten

- `pkg_interfaces` anlegen, Actions dorthin verschieben (Gesten, FaceFollow, `Listen`,
  Navigation), neu: `Speak`, `Detect`, `LocateObject`.
- `pkg_pib_bridge` kapselt `/play_audio_from_speech` und `/record_audio` hinter `Speak`/`Listen`.
- Sim-Umsetzung oder Mock für jede Fähigkeit: Sprache als Text-Echo, Gesten über Fake-Motoren,
  Erkennung aus den bekannten Objektpositionen der Welt.
- Gesten und FaceFollow nach `pkg_gestures` verschieben (eigene Commits). T1 und G1 beheben.
- Topic-Namen relativ, Namespace aus der Launch-Datei (`AGENTS.md` §8).
- Base-Image: `georg_interfaces` und pib-backend `datatypes` pinnen (S1).
- **Gate:** Ein Testskript ruft jede Action in der Sim einmal auf, inkl. Abbrechen. Alles grün.

### P5 Feste Missionen auf der neuen Struktur

- Task-Schleife aus `integrate` als `missions`-Modus behalten, mit `If`/`Wait`/`Remember`.
- Missionen mit String-IDs, Start und Abbruch per Service.
- Portieren: `nav2_test`, `greeting` (inkl. GreetPerson), `face_tracking` (T3 beheben),
  `party_reception`, `describe_scene`.
- Aufräumen: verschachtelte Altkopie, `__pycache__`, `bt/`, `tasks_bt/` (T7), doppelter
  `greet_action_client`, `pib-audio` (S2), `pkg_navigation`.
- **Nach dem Aufräumen:** Kopier-Check über das ganze Repo als pre-commit-Hook einschalten
  (`pylint --disable=all --enable=duplicate-code packages/`, `pass_filenames: false`). Vorher
  einmal laufen lassen und Treffer in `REVIEW.md` listen statt sie blind zu beheben.
- Taskmanager startet im Leerlauf und wartet auf den Startbefehl (`AGENTS.md` §9).
- **Gate:** Alle portierten Missionen laufen in der Sim durch. Mit eingebautem Fehler (Ziel
  unerreichbar) greifen die Priority-Regeln korrekt. Taskmanager-Container mitten in einer
  Mission neu starten → Georg bleibt stehen und startet nichts von selbst.

### P6 RAI als Gehirn (`agent`-Modus)

- RAI für Jazzy installieren, Version pinnen, Installationsweg in die README („Run").
- Agent mit Ollama (`qwen3:8b`). Tools nur als dünne Hüllen um L0-Actions (Navigate-to-place,
  Speak, Listen, Gesture, Detect, LocateObject, Wait).
- `writable` = genau diese Actions. `cmd_vel` und alle Sim-Extras auf `forbidden`.
- `whoami` für Georg: Fähigkeiten, Orte, Grenzen.
- Jede Bewegung geht durch L4 (in der Sim automatisch bestätigt, aber protokolliert).
- **Gate:** In der Sim lösen sich: „Fahr zum Tisch und sag, was du siehst", „Begrüß den Gast an
  der Tür", „Fahr ins Bad" (unerreichbar → sauberer Abbruch mit Meldung).

### P7 Wahrnehmung fürs Gehirn (nur so viel, wie RAI braucht)

- `pkg_perception` setzt nur `Detect` und `LocateObject` um: in der Sim aus der Welt, am Roboter
  über die vorhandene OAK-YOLO im pib-backend – **ohne** das Object-Detection-Paket umzubauen
  (gehört dem Object-Detection-Team).
- GroundingDINO über `rai_perception` nur auf Anfrage. Widersprechen sich beide, gewinnt YOLO für
  bekannte Klassen – als Konstante.
- Erkannte Objekte in `map`-Koordinaten in eine Ortsliste, die das Gehirn abfragen kann.
- **Am Roboter testen** (vorbereiten): Object Detection läuft dauerhaft auf dem pib und liefert
  `Detect`.
- **Gate:** In `Arena` findet Georg auf „Finde die Flasche" das Objekt, ohne dass ein Ort vorab
  eingetragen ist.

### P8 Eval-Prüfstand und Replay

- **Zuerst Burr ausschlachten:** Szenarien, Mocks, Sim-Integrationstests und „decision replay"
  aus `pkg_task_manager_burr` prüfen und übernehmen, was passt.
- **LLM-Planung mit `rai_bench`** (Tool Calling Agent Benchmark, läuft mit Mocks ohne Sim):
  eigene Aufgaben für Georgs Tools, Prüfung der Tool-Aufrufe. Modelle vergleichen
  (`qwen3:8b` gegen mindestens ein weiteres Ollama-Modell). Auswertung in der
  Streamlit-Ansicht von `rai_bench` – **kein eigenes Dashboard**.
- **Ganze Missionen in der Sim:** Szenario-YAML (Anweisung oder Mission, Welt, Startpose,
  Objektpositionen mit Streuung + Seed, eingebaute Fehler, Erfolgsbedingung aus
  `sim/ground_truth`). Runner headless, N Wiederholungen. Metriken: Erfolg, Fehlerart,
  Sicherheitsverletzungen, Zeit/Strecke vs. Referenz, Latenz pro Planungsschritt.
  Ergebnisse möglichst im CSV-Format von `rai_bench`, damit dieselbe Ansicht sie zeigt.
- Baseline: `missions` gegen `agent`. Nacht-Skript für die Windows-Aufgabenplanung.
- MCAP nur für fehlgeschlagene Läufe (je Szenario max. einer pro Nacht).
- **Profil `replay`** in `projectctl`: spielt eine MCAP ab, der Stack läuft darauf, anzusehen in
  Lichtblick. Gleicher Ablauf wie in Sim und am Roboter.
- **Gate:** `rai_bench` mit ≥ 2 Modellen, in der Streamlit-Ansicht sichtbar. Ein Nachtlauf mit
  ≥ 5 Szenarien × 10 Wiederholungen. Ein fehlgeschlagener Lauf lässt sich per `replay`
  nachstellen.

### P9 Exploration, Costmap, Sensorfusion

- `explore_lite` (m-explore-ros2) oder `frontier_exploration_ros2` – beide vergleichen, eins
  wählen, Entscheidung in `REVIEW.md`.
- `robot_localization` (EKF): Rad-Odom + Lidar-Odom + IMU.
- Gespeicherte SLAM-Karte mit benannten Orten (Lokalisierungsmodus).
- **Nav2-Pfadoptimierung:** MPPI-Parameter in der Sim mit dem Prüfstand aus P8 tunen.
  Messen: Fahrzeit, Strecke, wie oft er hängen bleibt – vorher gegen nachher.
- **Diagnose:** eigene Nodes melden ihren Zustand über `diagnostic_updater`, zusammengefasst mit
  `diagnostic_aggregator`. Liefert das pib-backend Spannung, Strom oder Temperatur, kommen die
  mit rein. In der Sim Fake-Werte. (Software-Seite zu „Elektronik debuggen".)
- **Gate:** Georg kartiert die unbekannte `Arena` selbst, die Costmap füllt sich, danach
  navigiert er mit der gespeicherten Karte. Getunte Nav2-Parameter sind im Prüfstand messbar
  besser als die alten. Die Diagnose-Übersicht zeigt alle eigenen Nodes.

### P10 Danach (nur wenn Zeit, sonst nur Analyse in `REVIEW.md`)

- IK aus dem pib-SDK aktivieren (Import in `pib_control.py` auskommentiert), in der Sim testen.
- Grasp – **nur Analyse, keine Umsetzung:**
  - Achsenkonvention prüfen: `pkg_grasp` und `choose_hand` werten `y < 0` als links, nach REP 103
    ist `+y` links. Klären, in welchem Frame die Koordinaten ankommen.
  - Vorschlag für einen Grasp-Test im Prüfstand: feste Testobjekte × 10 Versuche, Erfolgsquote,
    Ziel ≥ 7/10.
  - Eingabe für D(R,O): ausgeschnittene Punktwolke des Objekts (Maske aus der Erkennung auf dem
    Tiefenbild der Brustkamera) statt ContactDB-Name – wie das gehen würde, wer es baut.
  - Nicht Teil dieses Plans: Parallelgreifer und VLA (Teamentscheidung nach dem Hand-Test).
- Jetson Thor: Was muss sich ändern, damit Stack und LLM dort laufen (ARM, CUDA-Version,
  Modellgröße, Docker-Images)?
- Dritte Gehirn-Variante zum Vergleich: LLM erzeugt einen Behavior Tree (BehaviorTree.CPP),
  Messung im Prüfstand aus P8.

## Definition of Done (jede Phase)

- [ ] Sim-Gate grün, Ergebnis-JSON und Beweis-MCAP abgelegt
- [ ] Unit-Tests grün (neben dem Code, `test_*.py`)
- [ ] pre-commit grün (Pylint ≥ 9,5, Kopier-Check, README-Check)
- [ ] READMEs der betroffenen Pakete nach Vorlage, Diagramm neu generiert, Owner eingetragen
- [ ] Abschnitt in `REVIEW.md` geschrieben
- [ ] Annotierter Tag `rai-pN` gesetzt

## Vor dem Merge in `main`

`PLAN.md` und `REVIEW.md` in einem eigenen Commit löschen. Die Tags bleiben als Historie.
