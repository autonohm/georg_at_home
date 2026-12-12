# Plan: Branch `sim_vision_arm`

Arbeitsauftrag für Claude Code und Codex. Liegt nur auf diesem Branch im Wurzelordner und wird
vor dem Merge gelöscht. **Wie** Code aussieht, regelt `AGENTS.md` – dieser Plan regelt nur,
**was** in welcher Reihenfolge passiert. Steht hier etwas nicht, gilt `AGENTS.md`.

## Auftrag in einem Satz

Auf Basis von `taskmanager_rai` Georg in eine **realistische Simulation** bringen, dort **unsere
YOLO-Modelle** sehen lassen und dem **Arm Kinematik und Reichweite** geben. Jede Fähigkeit wird
**einzeln in der Simulation bewiesen** und lässt sich **einzeln wieder entfernen**. RAI und
Taskmanager sind nicht Teil dieses Laufs. Arbeite selbstständig Phase für Phase, bis Lenny
„Stopp" sagt.

Hintergrund und Wünsche: Abschnitt **Backlog** unten (Bezüge als I-Nummern). `PLAN_REVIEW.md` und
`FAQ.md` lesen, nicht ändern.

## Zielbild

Am Ende fährt Georg durch eine Umgebung, die wie eine echte Wohnung aussieht, erkennt Gegenstände
mit unseren eigenen Modellen, trägt sie in Karte und Costmap ein und weiß, was sein Arm von hier
aus erreichen kann. Alles in der Sim, alles nachprüfbar. Für den echten Roboter ist danach klar,
wie dasselbe dort läuft: eigene Modelle auf der Kamera, Brust-RGB-D-Kamera.

## Spielregeln

**Vorrang:** Sicherheitsregeln (unten) > `AGENTS.md` > dieser Plan.

**Durcharbeiten**
- Beende deine Runde nie, solange im Plan offene Schritte sind. Nach jedem fertigen Schritt:
  committen, Übergabe-Block aktualisieren, `git push -u origin HEAD`, sofort weiter.
- Die Zwei-Runden-Regel aus `AGENTS.md` §14 und die 30-Minuten-Regel heißen in diesem Lauf:
  unter „Offene Punkte" in `REVIEW.md` eintragen und mit dem nächsten **unabhängigen** Schritt
  weitermachen. Nie deswegen anhalten.
- Eine Abschlusszusammenfassung gibt es nur bei „Stopp" von Lenny oder wenn alle Phasen fertig sind.

**Fragen an Lenny** (I20)
- **Wichtige** Entscheidungen fragst du per `PushNotification`, kurz und mit deiner Empfehlung:
  Paketwahl, Abweichung vom Plan, Architektur, schwer Umkehrbares. Lenny antwortet in der
  Claude-App.
- Bis zur Antwort arbeitest du an Unabhängigem weiter. Gibt es nichts mehr, wartest du höchstens
  ~30 min; dann nimmst du deine Empfehlung und markierst sie unter „Offene Punkte" mit
  „Review: ohne Antwort von Lenny entschieden".
- Kleine Entscheidungen triffst du selbst und notierst sie. Codex kann nicht pushen: Er trägt
  wichtige Fragen als „Frage an Lenny: …" ein, Claude schickt sie nach dem Wechsel zuerst.

**Staffellauf: Claude Code und Codex im Wechsel**
- **Nie zwei Agents gleichzeitig** auf diesem Branch.
- **Übergabe-Block** ganz oben in `REVIEW.md`, max. 8 Zeilen, wird jedes Mal überschrieben:
  Agent, Zeit, **aktueller Branch**, Phase und Schritt, was fertig ist, nächster Schritt, offene
  Annahmen.
- Übergabe **nach jedem Commit** aktualisieren – das Token-Limit kommt ohne Vorwarnung.
  Spätestens alle ~15 Minuten Arbeit committen.
- **Start jeder Sitzung:** `AGENTS.md`, `PLAN.md`, Übergabe-Block lesen, auf den genannten Branch
  wechseln, `git status` prüfen. Uncommittetes vom Vorgänger nie verwerfen: prüfen, als
  `wip(<paket>): …` committen.

**Vor jeder Phase: erst schauen, was es schon gibt** (`AGENTS.md` §2)
- Dieses Repo, alle Branches (`git fetch --all`), das pib-backend, dann die Liste unten
  („Gemerkte Repos"), dann ROS-Index und GitHub.
- Gefunden: nutzen und anpassen, Version pinnen, im Abschnitt der Phase in `REVIEW.md` nennen.
- Dann superpowers `writing-plans`; vor jedem „fertig" `verification-before-completion`.
- Die Skills aus `AGENTS.md` §13 nutzen, die zur Phase passen (MuJoCo, DeepMind-Robotik).

**Git**
- Nur auf `sim_vision_arm` und den eigenen Phasen-Branches `sva/*`. Andere Branches nicht
  anfassen, nicht dorthin mergen, kein Force-Push.
- Kleine Commits, Conventional Commits, Scope = Paket (`AGENTS.md` §4). Ein Commit = ein Thema.
- **Keine KI-Zeilen in Commits:** kein `Co-Authored-By`, keine Zeile `Agent: …`, kein
  „Generated with". Wer was gemacht hat, steht in `REVIEW.md`.
- Verschieben und Ändern in getrennten Commits. Alten Code erst löschen, wenn der Ersatz in der
  Sim läuft.

**Rückbau: jede Phase einzeln entfernbar**
- Jede Phase entsteht auf einem eigenen Branch `sva/pN-<thema>`, abgezweigt von
  `sim_vision_arm`. Ist ihr Gate grün: `git merge --no-ff` nach `sim_vision_arm`, Tag `sva-pN`
  auf den Merge-Commit, beides pushen.
- Eine ganze Phase entfernen ist dann ein Befehl: `git revert -m 1 <merge-commit>`. Er steht pro
  Phase fertig in `REVIEW.md` unter „Rückgängig".
- Neues kommt **dazu**, statt Bestehendes zu ersetzen: neue Pakete, neue Welten, neue Parameter.
  Die Standardwerte bleiben, wie sie sind (heutige Welten, Wahrnehmung aus der Sim-Welt) –
  Abschalten ist dann oft nur ein Parameter.
- Änderungen an bestehenden Dateien in eigenen, kleinen Commits; `REVIEW.md` listet sie pro
  Phase unter „Berührt Bestehendes".
- Wird ein Gate nicht grün, bleibt die Phase auf ihrem Branch und wird nicht gemergt.

**Pakete anderer**
- Nicht umbauen (`AGENTS.md` §1.6). Braucht eine Phase dort eine Änderung: kleinstmögliche
  Anpassung (meist Config), eigener Commit, in `REVIEW.md` unter „Für Owner" mit Name markiert.
- `pkg_task_manager` und der RAI-Code bleiben in diesem Lauf unberührt. RAI-Integrationen
  bespricht Lenny später gesondert.

**Sicherheit**
- **Nur Simulation.** Nie das Profil `real` starten, nie `ROS_DOMAIN_ID` 0. Am echten Roboter
  und am pib-backend nichts ausführen – was dort zu tun ist, steht unter „Am Roboter testen".
- Keine Secrets und keine API-Keys ins Repo, kein `GEMINI_API_KEY` (`AGENTS.md` §13).

**Beweis statt Behauptung** (`AGENTS.md` §10)
- Eine Phase ist erst fertig, wenn ihr **Sim-Gate** grün ist. Unit-Tests allein reichen nicht.
- Jeder Gate-Lauf schreibt `results/<datum>/<was>.json`, dazu das MCAP des beweisenden Laufs.
  Nie Aufnahmen löschen oder überschreiben.
- **Ansehbar machen** (I13): Zu jedem Gate ein kurzes Video oder 2–3 Bilder aus der Sim neben
  dem MCAP (Kamerasicht, Erkennungen, Armpose). Lenny soll ohne Starten sehen, ob es stimmt.
- Was nur mit Mocks läuft, steht ausdrücklich in `REVIEW.md`.

**Umgebung**
- Lennys Windows-PC, Docker Desktop mit WSL2, GTX 1080 Ti (11 GB, Pascal) → CUDA-12-Varianten.
  Was eine neuere GPU braucht (z. B. vermutlich cuRobo), läuft hier nicht – notieren, für den
  Jetson Thor vormerken.
- Sprache: Code, Docstrings, READMEs auf Englisch. `PLAN.md` und `REVIEW.md` Deutsch.
- Owner neuer Pakete: Lenny. Owner bestehender Pakete nicht ändern.

## Nachvollziehbarkeit

Wie auf `taskmanager_rai`: **`REVIEW.md`** (neu für diesen Branch; die alte liegt auf
`taskmanager_rai`), **annotierter Tag pro Phase** (`sva-pN`), **Commit-Verlauf** als Changelog.
Keine weiteren Doku-Dateien (`AGENTS.md` §1.8).

`REVIEW.md` pro Phase, nur Stichpunkte, max. ~30 Zeilen: **Was** – **Warum** (Optionen →
Entscheidung → Folgen) – **Beweis** (Befehl, JSON, MCAP, Video/Bilder) – **Lenny prüft** (max. 5
Befehle) – **Am Roboter testen** – **Berührt Bestehendes** – **Für Owner** – **Rückgängig** –
**Offene Punkte**.

**Berichte** (Kameras am Roboter, Code-Bericht) stehen als eigene Abschnitte in `REVIEW.md` und
dürfen ausführlich sein: Ursache, Optionen mit Vor- und Nachteilen, Empfehlung, nächste Schritte.

## Gemerkte Repos – wo sie hingehören

Lennys gemerkte Repos sind Startpunkte für die Recherche, keine Pflicht.

| Repo | Phase | Wofür |
|---|---|---|
| `robocasa/robocasa` (RoboCasa365) | P1, P4 | Realistische Szenen und Objekte; Stand Recherche: nur Küchen, Wohnräume angekündigt |
| `ARISE-Initiative/robosuite` | P1 | Unterbau von RoboCasa |
| `google-deepmind/mujoco_menagerie` | P1, P3 | Fertige MuJoCo-Modelle (Möbel, Hände, Arme als Vorlage) |
| `kevinzakka/mujoco_scanned_objects`, `vikashplus/YCB_sim`, `joonhyung-lee/mujoco-ycb-dataset` | P1, P2 | Echte Objekte statt Boxen, damit YOLO etwas erkennt; YCB auch für spätere Greiftests |
| `HomeworldL/mesh_process` | P1 | Meshes für MuJoCo aufbereiten |
| `google-deepmind/robotics-antigravity-plugin` | alle | Skills aus `AGENTS.md` §13 |
| `huggingface/lerobot` | später | VLA / Lernen aus Demos – nicht in diesem Lauf; hat eine RoboCasa-Anbindung |
| `peteromallet/desloppify`, `iepathos/debtmap` | P4 | Über die neuen Pakete laufen lassen, nur Bericht |
| `roboninecom/STS32XX-Firmware`, `autonohm/ohm_athome` | – | Für diesen Lauf nicht relevant |

Dazu aus dem Backlog (I10): Erreichbarkeit mit **`DLR-MO/reachability_map`** (Lenny bevorzugt es:
Voxelkarte der erreichbaren Posen aus URDF + MoveIt-2-Config, für Jazzy, MIT; Ausgabe als Marker
und Punktwolke; nur Planungsgruppen mit einer Spitze, also je Arm eine Gruppe), Alternative
**REACH** (ROS-Industrial `reach` + `reach_ros2`). Außerdem cuRobo (GPU-Frage oben).

## Modul-Gedanke

Bleibt wie auf `taskmanager_rai`: Fähigkeiten (L1) hinter Schnittstellen aus `pkg_interfaces`
(L0) oder Standard-Nachrichten, die Sim (L2) bietet dieselben Topics wie der Roboter. Sicht
(YOLO) und Arm werden eigene Fähigkeiten, die später jedes Gehirn nutzen kann – auch RAI. Jede
Fähigkeit hat **genau eine Schnittstelle** und **genau eine aktive Umsetzung**; in der Sim und am
Roboter dieselbe Schnittstelle. `core.py` bleibt ohne ROS und ohne Georg-Wissen (`AGENTS.md` §3).

## Phasen

Reihenfolge der Phasen verbindlich, innerhalb einer Phase darfst du umsortieren. P1, P2 und P3
hängen kaum voneinander ab: hängt eine, weiter mit der nächsten und später zurück.

### P0 Bestandsaufnahme und Recherche (kurz halten, Ergebnis nur in `REVIEW.md`)

- **Arm:** pib-backend und pib SDK (`pib_sdk`, schon in `pkg_gestures` genutzt) nach IK,
  Armplanung und Armmodell durchsuchen, alle Branches. Danach `reachability_map`, REACH, cuRobo
  (GPU? STOMP/RRT*?), MoveIt 2 nach `AGENTS.md` §2. Beachten: `reachability_map` braucht ohnehin
  eine MoveIt-2-Config für pibs Arme – die liefert dann auch IK.
- **Sim:** RoboCasa: Version, Lizenz, Asset-Größe, MuJoCo-Version gegen unsere, lässt sich eine
  Szene ohne robosuite-Roboter in unsere MuJoCo-Sim laden? Welche Objektquellen passen?
- **Sicht:** Welche Klassen und Dateien haben die Modelle in `pkg_object_detection` (26
  Haushaltsklassen laut `pib_backend/README.md`)? Gibt es im pib-backend schon einen YOLO-Knoten?
- **Kameras am Roboter:** Wie kommen heute eigene Modelle auf die OAK-D Lite
  (`pkg_object_detection/pib_backend/`), und was ist für die Brust-RGB-D-Kamera geplant? Grundlage
  für den Bericht in P2.
- **Ergebnis:** je Thema „Optionen → Entscheidung → Folgen". Weicht eine Wahl vom Plan ab oder
  sind mehrere Pakete gleich gut: wichtige Frage an Lenny.

### P1 Realistische Simulation (I1, I1a, I23)

- Realistische Wohnumgebung aus einem fertigen Paket (RoboCasa, wenn P0 nichts dagegen findet)
  als zusätzliche Welt; die heutigen Welten bleiben und laufen weiter.
- Echte Objekte (gescannte bzw. YCB-Modelle) statt Boxen.
- Licht, Texturen und Objekte zufällig variieren (Domain Randomization) über einen Seed.
- Brust-RGB-D-Kamera als zusätzlicher Sensor, Frames nach REP 105.
- Fahren, Lidar, SLAM und Nav2 funktionieren in der neuen Welt unverändert.
- **Gate:** Georg fährt in der neuen Welt mit dem bestehenden Stack mehrere Ziele an; Lidar und
  Kameras liefern Daten. Bilder der Kameras bei zwei verschiedenen Seeds.

### P2 Unsere YOLO-Modelle – in der Sim und am Roboter (I2, I3, I23, I27)

- Kamerabilder der Sim laufen durch unsere YOLO-Modelle; Ergebnisse als Standard-Nachrichten
  (`vision_msgs`), mit Tiefe als 3D-Position.
- Die Wahrnehmung kann zwischen Sim-Wissen (heute, bleibt Standard) und echter Erkennung
  umschalten – per Parameter, dieselbe Schnittstelle nach oben.
- Erkannte Objekte landen in der Objektliste im `map`-Frame und werden für die Costmap
  bereitgestellt. Die Nav2-Config nur minimal ergänzen (Pakete anderer, siehe oben).
- **Bericht: eigene Modelle am echten Roboter** (I27, I23). Heute hat die Kamera-Software des
  pib-backends ihr YOLOv6 mit 80 COCO-Klassen fest eingebaut; unser Modell kommt nur über einen
  Umbau des Kamera-Images hinein (`install_into_pib_backend.sh`), der bei jedem pib-backend-Update
  verloren geht. Der Bericht erklärt verständlich, warum das so ist, beantwortet Lennys Frage
  „Warum nicht einfach die Version pinnen und gezielt updaten?" und vergleicht Wege (z. B. Version
  pinnen, eigenes Image, Änderung im pib-backend vorschlagen, YOLO auf dem Jetson statt auf der
  Kamera – derselbe Knoten wie in der Sim). Dazu die Brust-RGB-D-Kamera: welche Kamera, welcher
  Treiber, wo läuft die Erkennung, wie wird die Tiefe zur Objektposition. Mit Empfehlung; was sich
  ohne Roboter vorbereiten lässt, vorbereiten und unter „Am Roboter testen" eintragen.
- Kommst du an einer Stelle nicht weiter: nicht herumprobieren, sondern den Bericht ausführlich
  schreiben – Ursache, Optionen, Empfehlung.
- **Gate:** Georg fährt einen Raum ab und findet Objekte nur über die Kamera, mit Position nah an
  der Wahrheit der Sim; Erkennungsrate und Positionsfehler im JSON. Bild mit Boxen, Costmap mit
  eingetragenem Objekt. Bericht in `REVIEW.md`.

### P3 Arm: Kinematik und Reichweite (I10)

- **Vorhanden** (`pkg_pib_model`): URDF aus dem pib-3d-Modell, Umrechnung Motor ↔ Gelenk,
  benannte Posen als Action (in der Sim über Fake-Motoren), Vorwärtskinematik über
  `robot_state_publisher` (TF). **Fehlt:** IK, MoveIt-2-Config, Reichweite.
- IK für pibs Arme aus dem pib-backend; nur wenn dort nichts Brauchbares ist, ein etabliertes
  Paket (Entscheidung aus P0).
- Fähigkeit „Arm zu einer Pose bewegen" als Action, Abfrage „ist das erreichbar?" als schnelle
  Antwort mit Grund („zu weit", „Gelenkgrenze").
- Erreichbarkeit sichtbar in Lichtblick / RViz: was kann Georg von hier aus greifen? Bevorzugt
  mit `DLR-MO/reachability_map`.
- Kein Greifen in dieser Phase – nur Posen anfahren und Reichweite.
- **Gate:** Eine Reihe von Zielposen vor Georg: erreichbare werden genau angefahren, unerreichbare
  sauber abgelehnt; Fehler und Gelenkgrenzen im JSON. Bild oder Video der Armposen und der
  Reichweitenkarte.

### P4 Arena, Personen, Greif-Analyse, Code-Bericht (I1b, I22)

- Unsere @Home-Arena in RoboCasa-Optik nachbauen (I1b): Grundriss, Orte und Möbel aus
  `pkg_slam/maps/Arena_AtHome.yaml`; die YAML bleibt die Quelle. Kopfzeile „edit the script, not
  this file" aus den Welt-Dateien entfernen.
- Körperhaltung von Personen erkennen (I22), wenn sich Personen in der Sim einfach darstellen
  lassen; sonst nur Analyse.
- Greifen – **nur Analyse:** wie Greifposen (z. B. D(R,O)), Brustkamera und Reichweite aus P3
  zusammenkommen, was dafür fehlt.
- `desloppify` und `debtmap` über die neuen Pakete laufen lassen – **nur Bericht**, keine
  Änderungen daraus.
- **Gate:** Georg fährt in der nachgebauten Arena eine Tour über ihre Orte; Bilder der Arena.
  Analysen und Code-Bericht in `REVIEW.md`.

## Definition of Done (jede Phase)

- [ ] Sim-Gate grün, Ergebnis-JSON, Beweis-MCAP und Video/Bilder abgelegt
- [ ] Unit-Tests grün (neben dem Code, `test_*.py`)
- [ ] pre-commit grün (`AGENTS.md` §7, §12)
- [ ] READMEs der betroffenen Pakete nach Vorlage, Diagramm neu generiert, Owner eingetragen
- [ ] Abschnitt in `REVIEW.md` geschrieben, „Berührt Bestehendes", „Für Owner" und
      „Rückgängig" ausgefüllt
- [ ] Phasen-Branch per `--no-ff` gemergt, Tag `sva-pN` gesetzt, beides gepusht

## Vor dem Merge

- Offene Backlog-Punkte als GitHub-Issues anlegen (I15), `FAQ.md` in die zentrale README (I14).
- `PLAN_REVIEW.md` nach dem Abschluss der Durchsicht löschen, Entscheidungen stehen dann im Backlog.
- `PLAN.md` und `REVIEW.md` in einem eigenen Commit löschen. Die Tags bleiben als Historie.

## Backlog

Alles Offene an einer Stelle (ersetzt `ISSUES.md` und den Folgeplan aus `PLAN_REVIEW.md`, 12.12.).
Status in eckigen Klammern. Quellen: Lennys Roadmap vom 10.12.2026, Team-Board `orgs/autonohm/projects/1`
(Issue-Nummern in Klammern).

### Beschlossen (aus der Commit-Durchsicht)

- **014 `e5f7e36` → Namensraum `/georg/examples` wird `/examples`** (Lenny, 11.12.). Eigene Kanäle tragen
  das Präfix ihrer Fähigkeit wie `perception/…`, `safety/…`; ROS-Standard bleibt global; kein `/georg`
  und keine weiteren Namensräume (löst N13).
  - Ändern: `pkg_examples` Launch (`NAMESPACE`), `config/params.yaml` (Adressen!), `check_container.bash`,
    `README.md`; `templates/README_template.md`. AGENTS.md §8 „Names“ ist schon angepasst (11.12.).
  - Abnahme: `check_container.bash` grün (Reichweite 0,42 kommt an), `grep -rn '/georg/'` leer.

- **023 `c5c02f4` → Durcharbeiten-Regel in PLAN.md um die Frageregel ergänzen** (ISSUES I20). Ersetzt
  auch „Du musst nicht nachfragen“ (P0). Auflösung des Widerspruchs AGENTS.md §14 („nach 2 Runden
  stoppen“) gegen PLAN.md („nie anhalten“): Qualitätsfehler im eigenen Code → eintragen, weiter;
  wichtige Entscheidung (z. B. fremden Code trotz Regelverstoß übernehmen, Paketwahl, Abweichung
  vom Plan) → per Push fragen, unabhängig weiterarbeiten, max. ~30 min warten.
  - Abnahme: PLAN.md und Startauftrag von `georg-relay` sagen dasselbe (zweiter Chat).
  - Später, keine Priorität: AGENTS.md §14 Punkt 3 schärfen oder streichen.

- **027/028 (`pkg_pib_model`, `pkg_sim`, Burr-Übernahmen) → auf die Vorlage bringen** (Lenny, 11.12.).
  Pylint 10/10, aber AGENTS.md §5 nur teilweise: Kopf ohne 3–5 Stichpunkte, Logik in `__init__`,
  Callbacks `_on_…` statt `on_<event>`, Node-Name ohne `NODE_NAME`, Standardwerte im Code. Beispiel:
  `pkg_pib_model/.../fake_motors_node.py`.
  - Dazu pre-commit-Prüfung für Kopf-Stichpunkte und `on_`-Namen, damit es künftig auffällt.
  - Abnahme: Prüfung grün über alle Pakete; Gates unverändert grün.

### Neue Aufgaben

- **A1 · pib-backend: Kamera liest die Klassen eines Modells selbst** (low, Lenny 12.12.; I27). Generischer
  Archiv-Bauer in `ros_packages/camera/oak_d_lite/task_archives.py` liest Klassen und Ausgänge aus der
  `config.json` des NN-Archivs → jedes eigene Modell ist nur noch ein Manifest-Eintrag, kein
  `install_into_pib_backend.sh` mehr. Alles vorbereiten (Fork-Branch, Code, Tests, Commit-Nachricht =
  PR-Text mit Was und Warum); **den PR nie selbst abschicken** – Lenny öffnet ihn. pib-backend ist
  AGPL-3.0: der Fork bleibt AGPL und öffentlich.
- **A2 · Sim prüft Georgs echten Umriss** (Vorschlag 12.12.). Heute kollidiert die Sim als Kreis
  r = 0,2 m (`sim2d` und `simmj`), Odometrie ohne Rauschen (`odom_noise` 0.0) → Kollision mit dem
  Umriss aus P5 (Arme), Rauschen an, Gates prüfen beides. Dabei entscheiden: `simmj` behalten
  (später Arm-Physik) oder entfernen – lief in keinem Gate.
- **A3 · YOLO-Datensatz außerhalb von git ablegen** (Owner Elena). Aus dem Repo entfernt (12.12.),
  fürs Nachtrainieren (Q6) gebraucht.

### Offene Entscheidungen aus `taskmanager_rai` (REVIEW dort, N-Punkte)

- N11 `pkg_gestures`: Autoren unbekannt (`student`), Owner vorläufig Lenny.
- N14 Ungenutzte Tasks `face_follow.py`, `locate_object.py` – löschen?
- N15 Owner `pkg_task_manager` aus `package.xml` übernommen (`giu`) – bestätigen.
- N18 Kopien: `face_follow` in `pkg_gestures` doppelt, Node-Runner dreifach → zusammenführen?
- N19 Pylint-Grenzen nur über die Note geprüft → `fail-on=` nach Aufteilung von `build_arena`/`test_arena`?
- N21 Am Roboter fährt der Agent nie: Bedienerfreigabe (z. B. `ApprovePlan`) fehlt (I25).
- N26 Baseline feste Missionen gegen Agent: Arena-Missionen bauen oder am Roboter vergleichen?
- N27 Explorer-Wahl: Kriterien festlegen, Vergleich neu starten (I9).

### Wünsche (Lennys Liste, I-Nummern)

### Sim
- I1 · **[erledigt P1 (MolmoSpaces), P6 Splats läuft]** MuJoCo-Sim deutlich realistischer: realistische Wohnumgebungen aus einem fertigen Paket
  (RoboCasa, `robocasa/robocasa`, baut auf robosuite auf; dazu gemerkt: mujoco_menagerie,
  YCB_sim, mujoco-ycb-dataset, mujoco_scanned_objects, mesh_process). Bisher Arena als 2D-Fahrsim mit
  gerendertem Kamerabild.
- I1a · **[erledigt P1 (Wirkung mild, O9)]** Licht, Texturen und Objekte zufällig variieren (Domain Randomization), damit YOLO nicht nur
  bei einem Licht funktioniert. Neue MuJoCo-Lichteinstellungen nutzen; MuJoCos neuer
  Filament-Renderer (PBR) später prüfen, RoboCasa reicht vermutlich.
- I1b · **[erledigt P4 (THOR-Arena, Schlafzimmertür O17)]** Ganz hinten im Plan: unsere @Home-Arena in RoboCasa nachbauen. Grundriss, Orte und Möbel gibt
  es schon (`pkg_slam/maps/Arena_AtHome.yaml`), nur schlicht – in RoboCasa-Optik wäre sie top.
  Die YAML ist die Quelle; das alte Erzeuger-Skript (`pkg_sim/tools/`, nur lokal, E4) wird nicht
  gebraucht. Kopfzeile „edit the script, not this file“ aus den Welt-Dateien entfernen.

### Wahrnehmung
- I2 · **[erledigt P2 – Recall 0,14, Nachtrainieren offen (Q6)]** Unsere YOLO-Modelle direkt auf Sim-Bildern laufen lassen, statt der Weltinformation der Sim.
  Bsp.: Karte erkunden, dann etwas finden und damit arbeiten.
- I3 · **[teilweise P2 – Objektliste und Costmap ja, an RAI offen]** Erkannte Objekte an RAI geben bzw. in Costmap / SLAM-Karte eintragen (#48, #49,
  #57).
- I4 · **[→ I5]** → in I5 (VLM gehört zu RAI).
- I22 · **[nur Analyse P4]** Body Pose Estimation: Körperhaltung von Personen erkennen (#44).
- I23 · **[Sim erledigt P1, am Roboter offen (O3)]** RGB-D-Kamera in der Brust schon jetzt einplanen (Tiefe für Objektpositionen und Greifen).
  Am echten Roboter ein eigenes Thema wie I27: welche Kamera, welcher Treiber, wo läuft YOLO.
- I27 · **[Bericht P2 – Kamera-PR = A1]** Eigene YOLO-Modelle auf der OAK-D Lite: Die Kamera-Software des pib-backends hat YOLOv6
  (80 COCO-Klassen) fest eingebaut; unser Modell kommt nur über `install_into_pib_backend.sh`
  hinein und ist nach jedem pib-backend-Update weg. Frage: Warum nicht einfach die Version pinnen
  und gezielt updaten? Bericht mit Optionen und Empfehlung.

### RAI und Taskmanager
- I5 · **[offen]** RAI-Sachen nicht richtig übernommen: wir nutzen RAI, aber kaum die dafür vorgesehenen
  Integrationen – Eigenbau statt RAI-Werkzeuge. Dazu VLM: Qwen auch für Bilder (ex I4).
- I6 · **[offen]** Wie steuern wir Taskmanager / RAI? Heute über ROS-Dienste; das Burr-Panel liegt im alten
  Branch. Welche Bedienung brauchen wir in Lichtblick?
- I24 · **[offen]** Bleiben feste Missionen und RAI-Modus gleichrangig, oder wird RAI der Hauptweg?
- I7 · **[offen]** Taskmanager-Struktur verschachtelt (`pkg_task_manager/georg_task_manager/…`) – geht das
  besser? Gilt gefühlt für fast alle Pakete → Ordnerregel in AGENTS.md §4 (`pkg_x/x/x`)
  überdenken.

### Navigation
- I8 · **[offen]** Sensorfusion: Rad-Odometrie mit Lidar-Odometrie (+ IMU am Roboter) fusionieren (#19).
  Dafür sollte es ein fertiges Paket geben – vermutlich `robot_localization` (EKF), laut P9 schon
  im nav2-Image.
- I9 · **[offen – P9 auf taskmanager_rai begonnen (N27)]** Exploration: Plan (P9) passt grundsätzlich. Reihenfolge in P9 klären: Exploration,
  gespeicherte Karte, Sensorfusion, Hindernisse aus Tiefendaten.

### Arm und Greifen
- I10 · **[teilweise P3 – IK und Reichweite ja, cuRobo und Greifposen offen]** Inverse Kinematik / Armplanung mit cuRobo V2 statt MoveIt 2, Greifposen aus D(R,O) mit
  Live-RGB-D (Roadmap; #42, #43). Hinweis: cuRobo braucht vermutlich eine GPU ab Volta – 1080 Ti
  zu alt, Jetson Thor ok; prüfen.
  - Zuerst das pib-backend nach IK und Armplanung durchsuchen; nur wenn dort nichts ist, cuRobo.
  - Frage: Bietet cuRobo Planer wie STOMP oder RRT* fertig an?
  - Erreichbarkeit: `DLR-MO/reachability_map` oder REACH (`reach_ros2`) – lieber das erste, ggf.
    beide einplanen. Ziel: in Lichtblick / RViz jederzeit sehen, was Georg gerade erreichen kann, und RAI
    mitteilen, ob ein Objekt schon in Greifweite ist.
- I11 · **[offen]** Inverse Kinematik und RAI gemeinsam testen. Prinzip: RAI wählt nur Fähigkeiten mit klarem
  Namen (`grasp_object`, `place_object`, `hand_over`, `point_at`), die Fähigkeit macht Greifpose, IK
  und Bahn; Erreichbarkeit kommt als Antwort zurück („außer Reichweite, näher heranfahren“). Erst
  RAIs eigene Manipulations-Werkzeuge prüfen (I5). Heute: ein Werkzeug `gesture` (wave, offer_hand,
  rest); `PibPose` nutzt RAI nicht. Zeitpunkt: nach Autonomie und Wahrnehmung.

### Abnahme und Auswertung
- I12 · **[offen]** RAX (`robot-agent-exploration/rax`, Paper „Scaling Online Exploration for Robot Agents“):
  Coding-Agent baut sich wiederverwendbare Python-Skills für den Roboter. Anschauen, was wir für
  AGENTS.md lernen: Validieren, Testen, Aufbau, Darstellung der Ergebnisse.
- I13 · **[offen]** Ergebnisse: MCAPs gut, aber kein Video – Läufe sollen sich ansehen lassen. Welche Läufe
  brauchen MCAP und Video, welche Regel kommt in AGENTS.md? Missionen gegen Agent auf denselben
  Seeds vergleichen (N26)?

### Sicherheit
- I25 · **[offen (N21)]** Bedienerfreigabe für RAI-Fahrten am echten Roboter fehlt (N21): welche Fahrten brauchen
  Zustimmung, wer gibt sie, wie reagiert Georg bei einem Modellfehler?

### Repo und Team
- I26 · **[offen]** Was muss vor dem Merge nach `main` fertig sein? Wann Jetson Thor?
- I14 · **[offen]** Zentrale README fürs ganze Repo; die jetzige nicht löschen. Steht noch in keinem Plan; die
  heutige `README.md` (63 Zeilen, Stand vor dem Branch) bleibt. Vision: ein zentraler Baum, der alles
  auf einen Blick erklärt; in jeden Teil kann man hineinklicken, um mehr zu erfahren.
- I15 · **[offen]** GitHub Project Board und Issues lesen; `gh` fehlt (`sudo apt install gh`, `gh auth login`,
  `gh auth refresh -s read:project`).
- I16 · **[Info]** Gemerkte (starred) Repos: öffentlich lesbar, 14 Stück, Sim-Repos bei I1 eingetragen.
  RAX ist nicht darunter, siehe I12.
- I17 · **[beim Merge]** KI-Hinweise in Commits: neue Commits ohne; ob die alten umgeschrieben werden, entscheidet
  Lenny beim Merge nach `main` (Squash-Nachricht oder Rewrite).
