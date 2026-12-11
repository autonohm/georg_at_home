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

Hintergrund und Wünsche: `ISSUES.md` (Lennys Liste, Bezüge hier als I-Nummern). Lesen, nicht
ändern – genauso `PLAN_REVIEW.md` und `FAQ.md`.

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

Dazu aus `ISSUES.md` (I10): Erreichbarkeit mit **`DLR-MO/reachability_map`** (Lenny bevorzugt es:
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

### P6 Fotorealistische Kamera mit 3D Gaussian Splatting (Lennys Auftrag 2026-12-11)

- Kamerabild aus Splats statt aus dem MuJoCo-Raster: `gaussian_renderer` (MIT, der Renderer von
  DISCOVERSE, gepinnt) im bestehenden Kamera-Knoten. Physik, Lidar, Nav2 und die Topics bleiben.
- Eigenes GPU-Image (CUDA, PyTorch, gsplat) als eigenes Profil; ohne GPU läuft alles wie heute.
- Welten: zum Testen die DISCOVERSE-Scans; offen lizenziert selbst gebaut aus Infinigen Indoors
  (BSD) → Cycles-Bilder → Splat, das Mesh liefert die Physik; Notlösung InteriorGS + SAGE-3D
  (nur Forschung, nicht weitergeben). Splat-Dateien nie ins Git.
- Objekte: Google Scanned Objects (CC BY 4.0) über Mesh2Splat (BSD) als Splats.
- Jetson Thor (aarch64) erst danach prüfen; VLA-Training ist nicht Teil von P6.
- **Gate:** Georg fährt in einer Splat-Welt eine Tour; Kopf- und Brustkamera liefern Splat-Bilder
  mit mindestens 10 Hz, YOLO läuft darauf; Bilder und Bildrate im JSON.

## Definition of Done (jede Phase)

- [ ] Sim-Gate grün, Ergebnis-JSON, Beweis-MCAP und Video/Bilder abgelegt
- [ ] Unit-Tests grün (neben dem Code, `test_*.py`)
- [ ] pre-commit grün (`AGENTS.md` §7, §12)
- [ ] READMEs der betroffenen Pakete nach Vorlage, Diagramm neu generiert, Owner eingetragen
- [ ] Abschnitt in `REVIEW.md` geschrieben, „Berührt Bestehendes", „Für Owner" und
      „Rückgängig" ausgefüllt
- [ ] Phasen-Branch per `--no-ff` gemergt, Tag `sva-pN` gesetzt, beides gepusht

## Vor dem Merge

`PLAN.md` und `REVIEW.md` in einem eigenen Commit löschen. Die Tags bleiben als Historie.
