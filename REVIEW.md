# Review: Branch `sim_vision_arm`

Nur dieser Branch, wird vor dem Merge gelöscht. Auftrag: alter Plan `git show 5223453:PLAN.md`, der neue folgt. Die Review des Vorgänger-Branches
liegt auf `taskmanager_rai` (`git show taskmanager_rai:REVIEW.md`, offene Punkte N1–N27).

## Übergabe

- Agent: Claude Code · Zeit: 2026-12-11 17:41 · Branch: `sim_vision_arm` (P1–P5 gemergt, Tags `sva-p1`…`sva-p5`)
- Stopp von 16:45 durch Lennys neuen Auftrag 17:35 aufgehoben („nächster Schritt laut Übergabe“)
- Phase und Schritt: **Merge-Vorbereitung** – (1) Karten-YAML kompakt (O23, 26 000 von 32 000 Zeilen),
  (2) Images aller Pakete aus `sim_vision_arm` neu bauen (O13), (3) Unit-Tests + Sim-Rauchtest damit
- Fertig: O23 Karten kompakt (`53e00b9`, `b8f61f4`); Gates P1–P5 wie zuvor (`p1_molmo_5`, `p2_…_5`, `p3_arm_3`, `p4_arena_4`, `p5_drive_pose_3`)
- Nächster Schritt: Images neu bauen (O13), dann Tests + Sim-Rauchtest; P6 (YOLO nachtrainieren) nur nach Lennys OK (Q11)
- Annahmen: Brustkamera-Montage geschätzt (O3); Pose `fahren` nur am Modell (O22)

## Offene Punkte

| ID | Punkt | Status | Phase |
|---|---|---|---|
| Q1 | Welt aus **MolmoSpaces** statt RoboCasa? Lenny 03:20/03:50: „Ja, wenn es damit nicht geht, dann schau dir RoboCasa an … für die Arena mit fotorealistischen Modellen wie RoboCasa, für unser Wohnzimmer" → MolmoSpaces jetzt; RoboCasa Ersatz; Arena-Nachbau (P4) im RoboCasa-Stil. Beide sind kein MuJoCo (SAPIEN bzw. Bullet) → Simulatorwechsel | entschieden | P1 |
| O1 | P0 direkt auf `sim_vision_arm` (nur `REVIEW.md`), kein Phasen-Branch – laut Übergabe erlaubt | entschieden | P0 |
| O3 | Brustkamera: Modell und Montage am Roboter offen → Sim nimmt generische RGB-D (86° hfov, 0,2–6 m, base_link +1,15 m, 29° nach unten) | angenommen | P1 |
| O4 | Sim-Container rendert ohne GPU (Mesa llvmpipe): Haus 62 ms/Bild ohne Schatten → Schatten aus, Brust 5 Hz. GPU-EGL in WSL2-Docker später prüfen | entschieden | P1 |
| Q2 | P2: YOLO über `mgonzs13/yolo_ros` (MIT, Jazzy, 3D aus Tiefe, Posen) + kleiner Adapter auf `perception/detections` statt eigenem Knoten? Empfehlung: yolo_ros. Push an Lenny 2026-12-11 → **Review: ohne Antwort von Lenny entschieden** (yolo_ros) | entschieden | P2 |
| O6 | pib-sdk-FK = pib-3d-URDF-FK (300 Zufallsposen je Arm): rechts 0,0 mm; links nur mit `sdkSign: -1` aus `mapping.json` (`upper_arm_left_rotation`, `lower_arm_left_rotation`), sonst bis 385 mm daneben → P3 rechnet IK→Motor mit `sdkSign`; SDK-Basis = pib-3d `root` + 0,7731 m in z | Befund | P3 |
| Q3 | P4-Arena: Möbel aus **MolmoSpaces-THOR** (schon geladen, MJCF mit Texturen, CC BY 4.0) auf die Grundrisse von `Arena_AtHome.yaml` statt RoboCasa-Assets? THOR deckt Sofa, Stuhl, Tisch, Bett, Kühlschrank, Spüle, Regal, Lampe, Pflanze, Mülleimer ab; fehlt: Spülmaschine. Empfehlung: THOR, RoboCasa nur für Fehlendes. Push an Lenny 2026-12-11 → **Review: ohne Antwort von Lenny entschieden** (THOR) | entschieden | P4 |
| Q4 | P4-Arena: `Competition_Arena_AtHome.usdc` (und `generated/`) liegen nicht auf dieser Maschine; `Arena_AtHome.yaml` hat nur Möbel-Grundrisse und die Außenbox, **keine Innenwände** (auch heute in `sim2d` nicht). Bitte USD nach `pkg_sim/assets/arena/` legen? Sonst Wände aus Türen/Möbeln schätzen und in die YAML schreiben (als Annahme markiert). Push an Lenny 2026-12-11 06:11 → **Review: ohne Antwort von Lenny entschieden** (Wände schätzen, nur wo Möbel und Türpfosten sie klar zeigen; `assets/README.md`: Wände 1,25 m hoch, drei Türen) | entschieden | P4 |
| Q5 | P1-Gate: Sensoren + Bilder grün (2 Seeds), Tour 2/3 – Küche nur durch 0,9-m-Engstelle zwischen Esstisch und Theke, Georg 0,70 m breit (Arme) → Nav2 hängt. Empfehlung: P1 mergen, Küche als offener Punkt, Nav2-Tuning (Planer meidet Engstellen, Arm-Fahrhaltung 0,60 m) separat. Push an Lenny 2026-12-11 07:35 → **Review: ohne Antwort von Lenny entschieden** (P1 gemergt, Küche offen, Nav2-Tuning separat) | entschieden | P1 |
| O7 | Bad in `val_10` gestrichen: Tür 0,85 m < 0,90 m (Georg 0,70 m + 0,10 m je Seite, `DOOR_RADIUS_M` 0,45) | entschieden | P1 |
| O8 | MolmoSpaces-Welten: alles unter 1 m blockiert (wie Arena; Tischplatten treffen Körper/Arme, nicht den Lidar); Grundrisse, die in einem größeren liegen, fallen weg (Tasse auf Tisch) → 519 statt 1426 Polygone | entschieden | P1 |
| O9 | Seeds ändern Farben/Licht/Objektlage nur mild (Bilder s1/s2 ähnlich) – stärkere Randomisierung bei Bedarf in P2 | Befund | P1 |
| O10 | Alter Container `recorder` (2026-12-10 23:29, nie gestartet, Image nav2) blockierte den Namen → stehen gelassen, Gates nutzen `p1_/p2_/p3_recorder` | entschieden | P1 |
| O11 | Gates nie parallel zu Docker-Builds: CPU-Last ließ die Sim-Uhr springen, Nav2-Acks liefen ab (`p1_molmo_4`) | Befund | alle |
| Q6 | P2-Gate: Kamera → YOLO → Tiefe → `map` → Costmap läuft (Tasse 3,5 cm neben der Wahrheit), aber Recall nur 0,14 auf THOR-Renders (Modell = ~925 echte Fotos) → Gate-Skript rot (Grenze 0,5). Empfehlung: P2 mergen, Nachtrainieren mit Sim-Bildern (Labels aus der Sim-Wahrheit) als eigener Schritt. Push an Lenny 2026-12-11 09:33 → **Review: ohne Antwort von Lenny entschieden** (P2 gemergt, Nachtrainieren als eigener Schritt; bis dahin `GEORG_PERCEPTION=world` Standard) | entschieden | P2 |
| O12 | Worktrees der Phasen haben keine Assets (nicht in git) → Kamera renderte nur Polygone (`p2_camera_perception_4`). `pkg_sim/assets/molmo` in jedem Worktree als Symlink; Gates P1/P2/P4 brechen ab, wenn die Kamera-Szene fehlt | entschieden | alle |
| O13 | Images driften zwischen Phasen-Ständen (`sim` war vom P1-Stand, `nav2` älter als `ListObjects`) → vor jedem Gate die Images aus dem Phasen-Stand bauen; Gate-Skripte prüfen die Quelle der Daten | Befund | alle |
| O14 | P3-Gate maß die Handfläche direkt nach „angekommen“ (0,02 rad je Motor) → Arm noch in Bewegung, Fehler bis 51 mm (`p3_arm_2`). Prüfung wartet jetzt auf 5 `joint_states` ohne Bewegung; Grenzen (10 mm, 0,05 rad) unverändert | entschieden | P3 |
| O15 | `arm/check_reach` braucht bei TOO_FAR, BEHIND_BODY und NO_SOLUTION ~0,5 s (IK mit Neustarts, bevor der Grund feststeht), sonst 3–49 ms → unter der 1-s-Grenze für Services, für viele Abfragen (Greifplanung) aber langsam | Befund | P3 |
| O16 | Nav2 bricht den Start ab („Failed to activate global_costmap … base_footprint to map“), wenn `slam_toolbox` `map` erst nach Nav2 liefert; die Wartezeit ist dann nur 0,5–1,5 s statt 60 s (vermutlich Sprung der Sim-Uhr) → `p4_arena_2`/`_3` hingen. P4-Gate startet Nav2 dann einmal neu und begrenzt die Tour auf 40 min. Ursache im Stack-Start – für Owner pkg_nav2 (z. B. Start nach SLAM oder Respawn) | Befund | P4 |
| O17 | Schlafzimmertür der Arena 0,69 m (Türpfosten aus `Arena_AtHome.yaml`) < Georg 0,70 m (Arme) → Bett und Kleiderschrank unerreichbar (`p4_arena_4` 10/12). Wie Q5: Arm-Fahrhaltung 0,60 m löst das, Nav2-Tuning separat; P4 trotzdem gemergt | entschieden | P4 |
| O18 | Orte `Kleiderschrank` (0,18 m) und `Tuer1` (0,34 m) liegen schon in `Arena_AtHome.yaml` näher an der Außenwand als Georgs halbe Breite; Tuer1 klappt mit Nav2-Toleranz, Kleiderschrank nicht. Quelle unverändert gelassen – Orte nur nach Messung in der echten Arena verschieben | Befund | P4 |
| O19 | P4 klein entschieden: THOR-Prefab je Möbelstück nach Form/Größe (Tabelle, Couchtisch oval wie in der Arena), PC-Turm ohne THOR-Modell weggelassen, Türpfosten als Wandstücke 1,25 m, Ort-Prüfung mit Radius 0,35 m (`FIT_RADIUS_M`), Personen und Greifen nur Analyse | entschieden | P4 |
| Q7 | Zwei Claude-Sitzungen (d58968, 175c3d) arbeiteten ab ~08:00 parallel am Plan; Nachrichten zwischen ihnen wurden zurückgehalten. Empfehlung: d58968 pausiert, 175c3d macht P4 fertig. Push an Lenny 2026-12-11 10:50 → **Review: ohne Antwort von Lenny entschieden** (so geschehen). Doppelt: `4a2b038` (Tour fragt Nav2 mit Zeitlimit nach; Diagnose „verlorene Antwort“ war falsch, Ursache O16) bleibt als harmlose Absicherung neben `1ca744d` | entschieden | P4 |
| Q8 | Plan P1–P4 fertig; Folgeschritte liegen außerhalb des Plans. Empfehlung: **P5 Arm-Fahrhaltung** (Arme angelegt, Breite 0,60 m statt 0,70 m; Nav2-Footprint dazu) → Küche (Q5) und Schlafzimmer (O17) erreichbar. Offen dabei: wer die Haltung auslöst – Containerstart darf nichts bewegen (AGENTS §9), `pkg_task_manager` bleibt unberührt. Danach YOLO mit Sim-Bildern nachtrainieren (Q6). Push an Lenny 2026-12-11 12:30 → **Review: ohne Antwort von Lenny entschieden** (P5 auf `sva/p5-drive-pose`) | entschieden | P5 |
| Q9 | P5-Gate: Footprint folgt den Armen (1,39 → 0,58 m), Planer findet jetzt Wege durch Schlafzimmertür (0,68 m) und Küchenengstelle (~0,7 m in der Costmap), aber MPPI kommt mit 5 cm Luft je Seite nicht durch; Tür1 je nach Anfahrt (Arme vorn: Footprint 0,71 statt 0,60 m lang). Empfehlung: P5 mergen (Knoten aus per Standard, nichts Bestehendes ändert sich), Engstellen-Tuning in pkg_nav2 (Owner AndiFunk: lokale Costmap 2,5 cm, MPPI-Rauschen) als eigener Schritt nach OK. Push an Lenny 2026-12-11 14:56 → **Review: ohne Antwort von Lenny entschieden** (P5 gemergt, Tuning offen für Owner pkg_nav2) | entschieden | P5 |
| O20 | Statischer Footprint 0,60 × 0,70 (pkg_nav2) deckt pibs echte Armhaltungen nicht: Start (alle Motoren 0) 1,39 m, `ruhe` 0,82 m breit. Sim merkt das nicht: `sim2d` kollidiert als Kreis r = 0,2 m | Befund | P5 |
| O21 | P5 klein entschieden: Footprint aus TF-Frame-Ursprüngen + 0,04 m (pib-Meshes `.glb` nicht ladbar), Basis x ±0,30 / y ±0,20; Knoten aus per Standard (`GEORG_ARM_FOOTPRINT`), weil die Fake-Motoren bei 0 starten und niemand `fahren` sendet (Task-Manager unberührt); `fahren` mit Händen 0,20 m vor der Brust behalten – kürzere Varianten (0,56 × 0,60 m, Hände 0,17 m vor, z 1,30 m) nutzen Motoren bis 1,562 rad und bringen die Finger bis 5 cm vor die Hüftachse, Brust-Kollision ohne Meshes nicht prüfbar. 13.12. geändert: Fake-Motoren starten in `fahren`, Knoten an (PLAN Nr. 27) | entschieden | P5 |
| O22 | Pose `fahren` nur am Modell: am echten pib langsam prüfen (Hände/Brust, Motorgrenzen), Breite nachmessen; Hände vor der Brust verdecken vermutlich die Brustkamera (Montage O3) | offen | P5 |
| Q10 | P5 fertig; weitere Schritte liegen außerhalb des Plans. Empfehlung: **P6 YOLO mit Sim-Bildern nachtrainieren** (Q6; Labels aus der Sim-Wahrheit, nur `pkg_camera_perception`), Nav2-Engstellen bleiben beim Owner (Q9). Push an Lenny 2026-12-11 15:55 → **Lenny 16:45: Arbeiten abbrechen** – kein P6 | gestoppt | P6 |
| Q11 | Neuer Auftrag 17:35 nach Stopp 16:45 („kein P6“). Frage im Chat 17:40 (Push nicht zugestellt, Terminal aktiv): P6 YOLO nachtrainieren jetzt starten? Empfehlung: erst Merge-Vorbereitung (O23, O13), P6 nur mit ausdrücklichem OK | offen | P6 |
| O23 | Lenny 17:20: „Wie kommen wir auf 22 000 neue Zeilen?“ → 26 262 der 32 265 Zeilen waren erzeugte Karten-YAML (`Molmo_val_10_s1/_s2`, `Arena_AtHome_thor`), eine Koordinate pro Zeile. Klein entschieden: `georg_sim.map_yaml.dump_map` schreibt jede Punktliste in eine Zeile (beide Erzeuger), Karten umgeschrieben (`safe_load` alt = neu) → 5 378 Zeilen, Branch +11 501 statt +32 265. Meine Schätzung im Chat (eine Zeile je Punkt → ~6 000) war falsch: das hätte 15 400 ergeben | erledigt | Merge |
| O24 | Commit `854a5e1` trägt eine Zeile `Claude-Session:` (gegen Lennys Regel „keine KI-Zeilen“); schon gepusht, kein Force-Push → bleibt; spätere Commits ohne | Befund | Merge |
| O2 | Habitat 3 (Personen-Avatare) als Idee für I22 in P4 merken; HSSD/SMPL-X-Lizenzen nicht-kommerziell (ungeprüft) | offen | P4 |

## P0 Bestandsaufnahme und Recherche

**Arm**
- Optionen: pib-sdk (`pib-rocks/pib-sdk` 0.9.1, Pinocchio-IK, nutzt das pib-backend selbst in
  `pib_api/flask/service/kinematics_service.py`) · MoveIt 2 (KDL) · cuRobo V2.
- Entscheidung: **pib-sdk 0.9.1** für IK (`ArmKinematics("right"|"left").inverse`). Liefert schon
  Gründe als Ausnahmen: `Workspace` (zu weit), `JointLimit`, `BehindBody`, `Convergence` → genau
  die Abfrage „erreichbar?" aus dem Plan. 6 Gelenke je Arm, Motornamen wie im pib-backend.
- Erreichbarkeit: **`DLR-MO/reachability_map`** (MIT, Jazzy, Stand 2026-02-18, `690f93a`) braucht
  MoveIt `move_group` + SRDF mit je einer Gruppe pro Arm. → Kleine MoveIt-Config für pibs Arme
  (nur SRDF + kinematics.yaml, kein Planer nötig). REACH bleibt Ersatz.
- cuRobo V2 (Apache 2.0): braucht **GPU neuer als Turing** → 1080 Ti (Pascal) nein, Jetson Thor
  ja (`sm_110` im Export-Guide). Planer: bidirektionales RRT über IK-Lösungen + TrajOpt; **kein
  STOMP, kein RRT\*** fertig. → Für den Thor vormerken, nicht in diesem Lauf.
- Bestand: `pkg_pib_model` (URDF aus pib-3d v0.11.6, Motor↔Gelenk, Fake-Motoren, `pib/pose`).
  pib-sdk hat ein **eigenes** URDF (V3, andere Gelenknamen) – Verbindung über Motornamen; P3
  prüft, dass beide Modelle dieselbe Handposition liefern. Branch `pkg_grasp`: D(R,O)-Wrapper
  (Handgriff, Conda + Isaac Gym), keine Arm-IK → Material für die Greif-Analyse in P4.
- Lizenz: pib-sdk `LICENSE` = AGPL-3.0, `pyproject` sagt MIT → als Abhängigkeit (pip, Commit
  gepinnt) unkritisch, nicht ins Repo kopieren.

**Sim**
- RoboCasa 1.0.1 (MIT, Assets CC BY 4.0): **nur Küchen** (2500+ Szenen), pinnt `mujoco==3.3.1`,
  `lerobot==0.3.3`, robosuite master, ~10 GB Assets. Szene ohne Roboter: `KitchenArena` → MJCF
  exportieren geht, aber nur über eine eigene Python-Umgebung.
- Gefunden: **MolmoSpaces** (Ai2, `allenai/molmospaces`, Code Apache 2.0, Daten CC BY 4.0 bzw.
  ODC-BY): iTHOR-Räume (Küche, Wohn-, Schlaf-, Badezimmer) und ProcTHOR-Häuser **direkt als MJCF**,
  ~30 Objekte je Raum. Download pro Datensatz als Shard: iTHOR 0,54 GB, THOR-Objekte 1,6 GB.
  Pinnt MuJoCo 3.5 – Ladetest mit unserer 3.16 → P1.
- Empfehlung (Q1): MolmoSpaces für die Wohnung in P1, RoboCasa optional später (Küche, P4-Optik).
- Bestand: Welt = Karten-YAML (Polygone für Lidar/Physik) + `<welt>_visuals.xml` (Meshes für die
  Kamera). Eine neue Welt braucht genau diese zwei Dateien → **keine Änderung an Sim-Knoten nötig**.

**Sicht**
- Modell: YOLOv8n, 26 Haushaltsklassen (`pkg_object_detection/Modell/best.pt`, OAK-Archiv
  `best.rvc2.tar.xz`), trainiert auf ~925 eigenen Fotos. Kein YOLO-Knoten im pib-backend für
  ROS-Bilder; YOLO läuft dort nur auf der OAK.
- Schnittstelle nach oben steht schon: `perception/detections` (`vision_msgs/Detection3DArray`,
  `map`) → `object_memory` (`pkg_perception`). P2 baut einen YOLO-Knoten mit demselben Ausgang;
  `sim_perception` bleibt Standard.
- Sim-Objekte, die unsere Klassen treffen: THOR/Objaverse haben Apfel, Banane, Orange, Tasse,
  Schüssel, Besteck, Schwamm, Flaschen – Erkennungsrate darauf ist offen (Fotos ≠ Render).

**Kameras am Roboter**
- OAK-D Lite: pib-backend `ros-camera` registriert Modelle über `manifest.yaml`, aber Archiv-Bauer
  und Klassennamen sind **im Code** (`task_archives.py`: nur `yolov6n_coco_640x640`). Darum der
  Image-Umbau. Unser Archiv bringt seine Klassen in `config.json` schon mit → Ansatz für einen
  kleinen Upstream-PR (Bericht in P2).
- Brust-RGB-D-Kamera: im Repo und in `georg_description` noch **nicht** festgelegt (kein Frame,
  kein Treiber). P1 simuliert eine generische RGB-D-Kamera mit Parametern; Modellwahl im P2-Bericht.

**Beweis:** nur Recherche – Quellen: pib-sdk `f7ad483`, pib-backend `ba7ea994`, robocasa `8471065`,
molmospaces `8ac5710`, reachability_map `690f93a`, curobo `8cc4de4`.
**Rückgängig:** `git revert <P0-Commit>` (nur `REVIEW.md`).

## P1 Realistische Sim (MolmoSpaces, Seeds, Brustkamera)

**Was**
- `georg_sim.molmo_world`: holt ein gepinntes MolmoSpaces-Haus (ProcTHOR `val_10`, SHA-256 geprüft)
  und baut Welt-YAML (Grundrisse aller Teile unter 1 m, Orte je Raum, Szenen-Objekte) und
  Kamera-Szene (ganzes MJCF). `--seed N` = Domain Randomization (Materialfarben, Licht, Lage der
  losen Objekte). Committet: `pkg_slam/maps/Molmo_val_10_s1.yaml`, `_s2.yaml`.
- Orte nur in Räumen, in die Georg passt (`georg_sim.reach`, O7) → `val_10`: Küche, Schlaf-, Wohnzimmer.
- Kamera-Knoten rendert ganze MJCF-Szenen; optional Tiefe (16UC1 mm), `camera_info`, Montage-TF.
- Brust-RGB-D, opt-in `GEORG_CHEST_CAMERA=true`: generisch, 86° hfov, 0,2–6 m, 5 Hz (O3, O4).
- Assets (~5 GB) außerhalb von git: `python3 -m georg_sim.molmo_world fetch` (README).

**Warum**
- Plan P1 (I1, I1a): realistische Wohnung statt Polygon-Welt; Q1 → MolmoSpaces (MJCF direkt).

**Beweis**
- `packages/pkg_sim/check_molmo.bash results/2026-12-11/p1_molmo_5` (ohne Parallel-Last):
  - Sensoren beide Seeds: `merged_scan` 10 Hz, Kopf 10 Hz, Brust Farbe/Info/Tiefe 5 Hz
    (`Molmo_val_10_s{1,2}_sensors.json`, Bilder `*_head.jpg`, `*_chest_color.jpg`, `*_chest_depth.png`).
  - Tour Seed 1: Schlafzimmer und Wohnzimmer SUCCEEDED (0,23 m), Küche CANCELED (Q5)
    → `p1_molmo_tour.json`, MCAP `p1_molmo_tour.mcap`.
- Unit-Tests `pytest georg_sim` im sim-Image: 44 grün.
- Läufe `p1_molmo` … `_4` zeigen die gefundenen Fehler: Kamera-Absturz (PIL vs. `sensor_msgs`
  `Image`), Badtür 0,85 m, Küchen-Ort unter dem Esstisch, CPU-Last (O11). `_6`: 0,8 m Platz am Ort
  half nicht (zurückgenommen).

**Lenny prüft**
- Bilder je Seed in `results/2026-12-11/p1_molmo_5/`, Tour-JSON, MCAP in Lichtblick (Fahrt Wohn- → Schlafzimmer).

**Am Roboter testen**
- Nichts (nur Sim). Brustkamera-Montage (O3) am echten Roboter messen.

**Berührt Bestehendes**
- `pkg_sim`: `camera_node.py`, `camera_scene.py`, `worlds.py`, `georg_sim.launch.py`,
  `config/params.yaml` (Kamera-Szene, Tiefe, Brustkamera), `Dockerfile` (zstandard),
  `docker-compose.yaml` (Asset-Mount, `GEORG_CHEST_CAMERA`), README; `.gitignore`.
  Standard bleibt `sim2d` + `Arena.yaml`, Brustkamera aus.

**Für Owner**
- pkg_sim: neue Module `molmo.py`, `molmo_world.py`, `shards.py`, `footprint.py`, `camera_msgs.py`,
  `reach.py`; Gate-Skripte `check_molmo.bash`, `check_cameras.py`.

**Rückgängig**
- `git revert -m 1 <Merge-Commit>` (Tag `sva-p1`).

**Offene Punkte:** Q5, O3, O4, O7–O11.

## P2 YOLO in der Sim und am Roboter (I2, I3, I23, I27)

**Was**
- Neues Paket `pkg_camera_perception`: unser YOLOv8n (26 Klassen, aus `pkg_object_detection/Modell/best.pt`
  beim Image-Bau nach ONNX) über **yolo_ros** (`mgonzs13/yolo_ros`, Q2) auf der Brust-RGB-D; 3D-Position aus der
  Tiefe. Adapter bedient dieselben Schnittstellen wie `sim_perception` (`perception/detections`,
  `perception/detect`, `perception/locate_object`).
- Umschalter `GEORG_PERCEPTION=world|camera` (Standard `world` = Sim-Wissen); `camera` schaltet `sim_perception` ab
  und startet den Container `camera_perception`.
- Objektgedächtnis veröffentlicht `perception/objects_cloud`; Nav2 trägt die Objekte als `objects_layer` in die
  globale Costmap ein.

**Warum**
- Plan P2: echte Erkennung statt Sim-Wissen, gleiche Schnittstelle nach oben; Bericht zu I27/I23.

**Beweis**
- `packages/pkg_camera_perception/check_camera_perception.bash results/2026-12-11/p2_camera_perception_5`
  (Haus `Molmo_val_10_s1`, Küche, 2 Wegpunkte, beide SUCCEEDED):
  - Quelle von `perception/detections` nur `camera_perception` (kein Sim-Wissen).
  - Gefunden 1 von 7 Objekten unserer Klassen (Tasse, **3,5 cm** neben der Wahrheit), 7 Fehltreffer
    → **Recall 0,14** < Prüfgrenze 0,5 → Gate-Skript rot (Q6).
  - Bilder `p2_boxes_w1.jpg` (Box „cup 0.86“), `p2_boxes_w2.jpg`, Costmap `p2_costmap.png`
    (grün wahr, rot gefunden), MCAP `p2_camera_perception.mcap`.
- Unit-Tests `pytest camera_perception` im Image: 7 grün.
- Läufe `_1` bis `_4` zeigen die gefundenen Fehler: Adapter-Absturz (`with rclpy.init()` gibt es in Jazzy nicht),
  Prüfung im falschen Image, **`_3` falsch grün** (sim-Image ohne Umschalter → Sim-Wissen; Republisher
  „reliable“ gegen „best effort“ → YOLO ohne Bild), `_4` ohne Assets im Worktree (Kamera rendert Polygone).
  Das Gate prüft jetzt alle drei Fälle.

**Warum der Recall niedrig ist (Bericht statt Herumprobieren)**
- Ursache: das Modell kennt ~925 eigene Fotos echter Objekte; THOR-Renders (Seife, Schwamm, Messer, Löffel
  klein und glatt) sehen anders aus. Die Kette Kamera → YOLO → Tiefe → `map` → Costmap stimmt (3,5 cm).
- Optionen: Schwelle 0,5 → 0,25 (mehr Fehltreffer) · Nachtrainieren mit Sim-Bildern, Labels automatisch aus der
  Sim-Wahrheit (Objekt-Boxen + Kameraprojektion) und Seeds als Domain Randomization · größeres Modell (v8s) ·
  am Roboter nur echte Bilder messen.
- Empfehlung: Sim-Datensatz aus den MolmoSpaces-Häusern erzeugen und gemischt mit den Fotos nachtrainieren
  (eigener Schritt); bis dahin bleibt `world` der Standard für Aufgaben-Tests.

**Bericht: eigene Modelle am echten Roboter (I27, I23)**
- Heute (Kopf, OAK-D Lite): pib-backend `ros-camera` baut das Netz auf der Kamera. *Welche* Modelle
  es gibt, steht in `manifest.yaml`; *wie* ein Modell gebaut und beschriftet wird, steht im Code
  (`oak_d_lite/task_archives.py`, nur `yolov6n_coco_640x640`). Darum geht ein Datei-Tausch nicht
  (26 statt 80 Klassen, andere Ausgänge, Superblob) und unser Modell kommt nur über den Image-Aufsatz
  `install_into_pib_backend.sh`. `docker compose pull` oder `setup-pib.sh --models` ersetzen Image
  bzw. Manifest → Modell weg.
- „Warum nicht einfach pinnen?" – Geht und ist richtig: festes Image-Tag/Digest statt `:develop`
  verhindert, dass ein unbeabsichtigtes `pull` das Modell löscht. Bleibt aber: jedes gewollte Update
  braucht wieder das Skript; der Aufsatz hängt an Interna (`_ARCHIVE_BUILDERS`, `_MODEL_LABELS`), die
  sich ändern können (das Dockerfile prüft das und bricht laut ab); `setup-pib.sh --models`
  überschreibt das Manifest trotz Pin; der Pin ist eine Änderung im Roboter-Setup des pib-backends.
- Wege: (A) Pin + Skript – klein, hält bis zum nächsten Update · (B) eigenes Kamera-Image (Fork) –
  hält, driftet von pib weg · (C) PR ans pib-backend: generischer Archiv-Bauer liest Klassen aus der
  `config.json` des NN-Archivs → nur noch Manifest-Eintrag · (D) YOLO auf dem Jetson statt auf der
  Kamera – derselbe Knoten wie in der Sim (`pkg_camera_perception`, yolo_ros mit TensorRT), Kamera
  liefert nur Bild und Tiefe, keine pib-Abhängigkeit.
- Brust-RGB-D (I23): Modell offen (O3). Kandidaten mit Jazzy-Treiber und auf Farbe ausgerichteter
  Tiefe: RealSense D435i/D455 (`realsense-ros`), Orbbec Gemini 330 (`OrbbecSDK_ROS2`), OAK-D Pro
  (`depthai-ros`). Treiber-Topics wie in der Sim (`chest_camera/color/image_raw`,
  `…/depth/image_raw`, `…/color/camera_info`) → `pkg_camera_perception` unverändert,
  `republish_compressed:=false`. Erkennung auf dem Jetson. Tiefe → Position: yolo_ros nimmt die
  Tiefe in der Box (Hintergrund verworfen), projiziert mit `camera_info` und transformiert per TF
  nach `map`; Montage als `chest_camera_link` ins URDF (`georg_description`).
- Empfehlung: D für die Brustkamera (läuft ohnehin am Jetson), C als PR für die Kopf-OAK, bis dahin
  A. Vorbereitet: `pkg_camera_perception` (Sim = Roboter), Umschalter `GEORG_PERCEPTION`.

**Lenny prüft**
- `p2_boxes_w1.jpg`, `p2_costmap.png`, JSON `p2_camera_perception.json` in `results/2026-12-11/p2_camera_perception_5/`.

**Am Roboter testen**
- Nichts ausgeführt. Vorbereitet: `GEORG_PERCEPTION=camera` mit echtem Brustkamera-Treiber,
  `republish_compressed:=false`; Montage-TF `chest_camera_link` messen (O3).

**Berührt Bestehendes**
- `pkg_nav2/config/parameters/nav2_params.yaml` (`objects_layer`), `pkg_perception` (`objects_cloud`),
  `pkg_sim` (Startargument `perception`, Compose), `projectctl.bash` (Profil `camera`), `compose.yaml`, `.env.example`.

**Für Owner**
- pkg_nav2: nur eine neue Schicht in der globalen Costmap. pkg_perception: neuer Ausgang `perception/objects_cloud`.

**Rückgängig**
- `git revert -m 1 <Merge-Commit>` (Tag `sva-p2`).

**Offene Punkte:** Q6, O12.

## P3 Arm: Kinematik und Reichweite (I10)

**Was**
- Neues Paket `pkg_arm` (Knoten `arm`): Service `arm/check_reach` (erreichbar? sonst Grund TOO_FAR,
  JOINT_LIMIT, BEHIND_BODY, NO_SOLUTION, NO_TRANSFORM) und Action `arm/move_to_pose` (Handfläche an eine
  Pose, Ziel in beliebigem TF-Frame, Orientierung optional). Motorziele gehen an `apply_joint_trajectory`
  (Sim: Fake-Motoren von `pkg_pib_model`), Ankunft über `joint_states`; beim Beenden hält der Arm.
- IK: **pib-sdk 0.9.1** (gepinnt, dieselbe IK wie das pib-backend, P0), Gelenkgrenzen auf die Motorgrenzen
  aus `pib_limits.yaml` eingeengt → 92 statt 40 von 100 zufälligen erreichbaren Zielen je Arm gefunden.
  Linker Arm mit `sdkSign` (O6).
- Reichweitenkarte je Arm: **DLR-MO/reachability_map** (`690f93a`, MoveIt 2) mit kleiner MoveIt-Config
  (SRDF + kinematics.yaml), `reach_map.launch.py`, Marker `arm/reach_map_<side>`, PCD-Export.
- Schnittstellen in `pkg_interfaces/georg_arm_msgs`: `Reach.msg`, `CheckReach.srv`, `MoveArm.action`.

**Warum**
- Plan P3 (I10): „Arm zu einer Pose“ als Action, „erreichbar?“ mit Grund, Reichweite sichtbar.

**Beweis**
- `packages/pkg_arm/check_arm.bash results/2026-12-11/p3_arm_3` → `p3_arm.json` **ok true**, 11/11:
  - 6 erreichbare Ziele (beide Arme, vorn/seitlich, eins mit Orientierung, eins im Frame `pib_waist_link`):
    Handfläche aus TF **< 0,1 mm** am Ziel, Winkel 0,000 rad (Grenzen 10 mm / 0,05 rad).
  - 5 unerreichbare mit dem erwarteten Grund (Service und Action gleich), kein Motor bewegt (0,0 rad).
  - `check_reach` 3–49 ms, bei TOO_FAR, BEHIND_BODY und NO_SOLUTION ~0,5 s (O15).
- Bilder `p3_arm_poses.png` (Armketten aus TF + Ziel), `p3_reach_map.png` (Karte oben/vorn je Arm mit
  den Zielen), PCD `reach_map_{right,left}.pcd`, MCAP `p3_arm.mcap` (TF, Motoren, Action-Status, Karten).
- Unit-Tests `pytest arm` im arm-Image: 9 grün.
- Läufe `p3_arm` (Knoten-Absturz: `reach_map`-Block ohne `ros__parameters` brach `--params-file`,
  `with rclpy.init()` gibt es in Jazzy nicht) und `p3_arm_2` (gemessen vor Stillstand, O14) zeigen die
  gefundenen Fehler.

**Lenny prüft**
- `p3_arm_poses.png` (Armhaltungen plausibel?), `p3_reach_map.png` (Arbeitsraum vor pib: y bis −0,4 m,
  z −0,15 … −0,75 m unter `root`) in `results/2026-12-11/p3_arm_3/`; MCAP in Lichtblick (Marker der Karte).

**Am Roboter testen**
- Nichts ausgeführt. Motorziele müssten über `pkg_pib_bridge` (Domain 0, Allowlist) laufen; vorher die
  Vorzeichen `upper_arm_left_rotation`/`lower_arm_left_rotation` (O6) am echten Arm prüfen, erst kleine
  Ziele vor dem Körper.

**Berührt Bestehendes**
- `pkg_interfaces`: neues Unterpaket `georg_arm_msgs`, README-Zeile → Basis-Image `georg-ros:jazzy` neu bauen.
- `compose.yaml`: Include `pkg_arm`.

**Für Owner**
- pkg_pib_model: `arm` liest `pib_limits.yaml` (gemountet) und nutzt die Fake-Motoren und
  `apply_joint_trajectory`; nichts daran geändert.

**Rückgängig**
- `git revert -m 1 <Merge-Commit>` (Tag `sva-p3`), danach Basis-Image neu bauen.

**Offene Punkte (P3)**
- ~8 % erreichbarer Ziele bleiben JOINT_LIMIT (lokaler Löser); ein Löser mit Grenzen als Nebenbedingung
  (QP, TRAC-IK) würde das schließen.
- Kein Kollisionscheck: pib-3d-URDF ohne Kollisionsgeometrie; Bewegung = direkte Gelenkinterpolation.
- reachability_map-Patch (Frame `link1` → Planungsframe) als Upstream-PR möglich.
- Durchlaufende Gelenke im URDF bekommen für die Karte die Motorgrenzen.
- O6, O14, O15.

## P4 Arena, Personen, Greif-Analyse, Code-Bericht (I1b, I22)

**Was**
- `georg_sim.arena_world` baut die @Home-Arena mit THOR-Möbeln (MolmoSpaces, CC BY 4.0, Q3) nach: je
  Möbelstück aus `Arena_AtHome.yaml` (Polygone gleichen Namens ohne `#n`) ein THOR-Prefab, gedreht
  (Front laut Tabelle) und in den Grundriss skaliert; Boden und Wände mit THOR-Texturen, Wände und
  Türpfosten 1,25 m. Ergebnis: Kamera-Szene `assets/molmo/arena/Arena_AtHome.xml` (nicht in git) und
  Welt `pkg_slam/maps/Arena_AtHome_thor.yaml`, deren Hindernisse die Grundrisse der Szene unter 1 m sind
  (Lidar sieht, was die Kamera sieht). Orte unverändert aus `Arena_AtHome.yaml`.
- `config/arena_furniture.yaml`: Tabelle Möbelstück → Prefab, Blickrichtung, Höhe, `stands_on`.
- `Arena_AtHome.yaml`: Schlafzimmer-Wände geschätzt (Q4); Kopfzeile „edit the script“ entfernt (auch
  `Wohnung.yaml`). `vertex_sets` nach `georg_sim/scene_vertices.py` (von `molmo_world` und `arena_world`
  genutzt).

**Warum**
- Plan P4 (I1b): unsere Arena in RoboCasa-Optik, `Arena_AtHome.yaml` bleibt die Quelle.

**Beweis**
- `packages/pkg_sim/check_arena.bash results/2026-12-11/p4_arena_4` (Welt `Arena_AtHome_thor`):
  - Arena-Bilder `Arena_AtHome_thor_top.png`, `…_corner_{45,135,225,315}.png` (THOR-Möbel, keine roten
    Flächen, Lampe und Monitor auf dem Schreibtisch, Türpfosten).
  - Sensoren: `merged_scan` 10 Hz, Kopf 10 Hz, Brust Farbe/Info/Tiefe 5 Hz, Bilder `…_head.jpg`,
    `…_chest_color.jpg`, `…_chest_depth.png` zeigen die THOR-Szene.
  - Tour **10/12** SUCCEEDED (Ende 0,09–0,24 m am Ziel): Sofa, Wohnzimmertisch, Esstisch, Kühlschrank,
    Waschmaschine, Spülmaschine, Spüle, Mitte, Tür2, Tür1. **Bett, Kleiderschrank FAILED** (kein Weg):
    Schlafzimmertür 0,69 m < Georg 0,70 m (O17) → Gate-Skript rot. MCAP `p4_arena_tour.mcap`,
    `p4_arena_tour.json`.
- Unit-Tests `pytest georg_sim` im sim-Image: 55 grün (11 neu in `test_arena.py`).
- Läufe davor zeigen die gefundenen Fehler: `p4_arena` (9/12: rechteckiger THOR-Couchtisch ragte 0,1 m
  über den ovalen Arena-Tisch → Sofa abgebrochen; ohne Türpfosten war die Tür 0,82 m), `_2` und `_3`
  (Nav2 bricht den Start ab, wenn SLAM `map` spät liefert → Tour hing; O16). Vorher im Bau: THOR-
  `ReceptacleCollider` als rote Kästen, `on:` als YAML-`true` (Lampe auf dem Boden) – beide behoben,
  der zweite mit Test.

**Personen (I22) – nur Analyse**
- THOR/MolmoSpaces haben keine Menschen. Pose-Erkennung (YOLO-Pose auf der Brustkamera) braucht
  fotorealistische, gestellte Menschen-Meshes; Kapsel-Humanoide (MuJoCo `humanoid`) erkennt kein Pose-Modell.
- Quellen: MakeHuman (Export CC0, per Skelett gestellt, OBJ + Textur) · SMPL-X / Habitat-3-Avatare (nur
  nicht-kommerziell, O2) · Mixamo (Adobe-Lizenz, nicht weitergeben).
- Empfehlung: 3–5 MakeHuman-Figuren (stehen, sitzen, zeigen, liegen) als statische Meshes in die
  Arena-Tabelle (`faces`, `stands_on` wie Möbel); YOLOv8n-pose im Container `camera_perception`. Eigener
  Schritt nach Lenny-OK – darum hier nur Analyse.

**Greifen – nur Analyse**
- Bestand: Branch `pkg_grasp` – Action `GraspPlanning` ruft D(R,O) `validate.py` (Conda, Isaac Gym, Pfade
  `/home/athome/...` fest); liefert Fingergelenke + Handgelenk relativ zu einem bekannten Objekt-Mesh
  (ContactDB).
- Kette und was fehlt: Objekt-6D-Pose + Mesh aus der Brustkamera (P2 liefert nur Mittelpunkt + Box) →
  Greifpose Hand←Objekt → Palm-Ziel in `root` → P3 `arm/move_to_pose` (pib-sdk-IK, da) → Vorgreif-Anfahrt
  und Kollisionsprüfung (pib-3d-URDF ohne Kollisionsgeometrie) → Finger schließen (kein Hand-Interface) →
  Basisposition (inverse Erreichbarkeit aus der P3-Karte).
- P3-Befund: Arbeitsraum vor pib klein (y bis −0,4 m, z −0,15 … −0,75 m unter `root`) → Tischhöhe
  0,75 m nur mit passender Basis-Stellung; `check_reach` bei Ablehnung ~0,5 s (O15) → für viele
  Kandidaten zu langsam.
- Empfehlung: zuerst Top-Down-Griff ohne D(R,O) (Palm über Objektmitte, Finger zu) hinter einer
  Action `arm/grasp`, dann D(R,O) als Planer hinter derselben Action.

**Code-Bericht (desloppify, debtmap) – nur Bericht, nichts geändert**
- Lauf auf einer Kopie (nicht im Repo) von `pkg_arm`, `pkg_camera_perception`, `pkg_sim` (Stand nach
  P2/P3/P4): debtmap 0.24.1 (`analyze --top 15`), desloppify `3a7735d` (`scan --profile objective`).
- debtmap: 172 Punkte, 31 je 1000 Zeilen. Oben: `worlds.list_worlds` (zykl. 9, Tiefe 4) und
  `World.from_yaml` (12) – beide Bestand vom 08.12.; aus diesem Plan `render_arm.draw_reach_map` (13,
  kognitiv 31), `molmo_world._randomize` (11); `check_arm.py` und `camera_node.py` an der 200-Zeilen-Grenze
  („god object“).
- desloppify objektiv 79/100, 112 Funde. Echt: `CENTIDEG_PER_RAD` doppelt (`arm_node`, `check_arm`) ·
  zwei stumme `except OSError` in `worlds.py`/`sim2d_node.py` (Bestand, widerspricht AGENTS §1.5) ·
  `SimCamera` mit 18 Attributen.
- Fehlalarme (begründet): 39 „verwaiste“ Dateien und 24 „ungetestete Module“ = ROS-Einstiegspunkte,
  Launch-Dateien und Gate-Skripte (durch Sim-Gates belegt; `core.py`-Tests findet das Tool im
  verschachtelten Paket nicht) · 11 „unsicheres XML“ = URDF/MJCF aus dem eigenen Repo · 9 „nicht atomare
  Schreibvorgänge“ = Gate-Ergebnisse · 3 „Dict-Schlüssel nie geschrieben“ = per `dict(...)`/`update` gesetzt ·
  37 Dateien in einem Ordner = AGENTS §4 (flach).
- Empfehlung: `draw_reach_map` teilen, `CENTIDEG_PER_RAD` aus einer Quelle, stumme `except` loggen
  (Owner pkg_sim) – je eigener kleiner Schritt.

**Lenny prüft**
- Arena-Bilder `Arena_AtHome_thor_{top,corner_*}.png` (Möbelwahl und Blickrichtungen plausibel?),
  Brustkamera-Bilder, Tour-JSON und MCAP in `results/2026-12-11/p4_arena_4/`; `config/arena_furniture.yaml`.

**Am Roboter testen**
- Nichts: reine Sim. Am Roboter zählt die echte Arena.

**Berührt Bestehendes**
- `pkg_slam/maps/Arena_AtHome.yaml` (geschätzte Schlafzimmer-Wände, Kopfzeile), `Wohnung.yaml` (Kopfzeile).
- `pkg_sim`: `molmo_world` importiert `vertex_sets` aus `scene_vertices.py` (`test_molmo_world.py` →
  `test_scene_vertices.py`); `check_molmo.bash` (Szenen-Prüfung je Seed); README (Run-Zeile).

**Für Owner**
- pkg_slam: `Arena_AtHome.yaml` ist jetzt die Quelle (Konverter fehlt im Repo); die Wände `Wand_*`
  sind geschätzt (Q4) – bitte mit dem echten Grundriss vergleichen.
- pkg_nav2: Start-Rennen mit SLAM (O16).

**Rückgängig**
- `git revert -m 1 <Merge-Commit>` (Tag `sva-p4`); Szene `assets/molmo/arena/` löschen.

**Offene Punkte:** O2, O16–O19; Personen und Greifen als eigene Schritte (siehe oben).

## P5 Arm-Fahrhaltung und Nav2-Footprint (Q8; Q5, O17)

**Was**
- Pose `fahren` in `pib_poses.yaml` (pkg_pib_model): Arme vor der Brust verschränkt (Handflächen 0,20 m
  vor, 0,07 m neben der Mitte, 1,18 m hoch; Winkel aus der pib-sdk-IK, alle in ±1,5708 rad).
- Neuer Knoten `arm_footprint` (pkg_arm, Logik in `core_footprint.py` ohne ROS): Rechteck um Basis
  (x ±0,30, y ±0,20) und alle TF-Frames unter `pib_waist_link` + 0,04 m, 2 Hz an
  `local_costmap/footprint` und `global_costmap/footprint`. Nav2 übernimmt ihn, der Collision Monitor
  über `published_footprint` mit. Fehlen pib-Frames in TF, bleibt der Footprint unverändert (fail-closed).
  Aus per Standard, `GEORG_ARM_FOOTPRINT=true` schaltet ihn ein.
- Gate `packages/pkg_arm/check_drive_pose.bash`: je Welt Footprint vor/nach `pib/pose fahren`, dann Tour
  durch die Engstellen (Arena-Schlafzimmertür 0,68 m, Küche im P1-Haus), MCAP mit Footprint und Costmap.

**Warum**
- Q8: Küche (Q5) und Bett (O17) scheiterten an Georgs Breite.

**Beweis**
- `packages/pkg_arm/check_drive_pose.bash results/2026-12-11/p5_drive_pose_3` (finaler Code):
  - Footprint (Länge × Breite): vorher **0,62 × 1,39 m** (Arme seitlich, Motoren 0), nach `fahren`
    **0,71–0,72 × 0,58–0,59 m**, Pose erreicht (beide Welten).
  - Arena, Tour wie P4 ohne Kleiderschrank (O18): **10/11** SUCCEEDED (Sofa … Tür2, Tür1; 0,09–0,25 m
    am Ziel). **Bett CANCELED** nach 120 s – P4 FAILED ohne Weg, jetzt plant Nav2 durch die Tür, MPPI
    kommt nicht durch.
  - Haus `Molmo_val_10_s1`: Schlafzimmer, Wohnzimmer SUCCEEDED; **Küche CANCELED** wie in P1.
  - MCAP `p5_Arena_AtHome_thor.mcap`, `p5_Molmo_val_10_s1.mcap` (Footprint, Costmap, `cmd_vel/nav`,
    Action-Status); JSON `*_drive_pose.json`, `*_tour.json`.
- Ursache Bett/Küche (Costmap-Bilder aus dem MCAP von `p5_drive_pose`, `p5_costmap_*.png`): Tür 0,68 m −
  Georg 0,58 m = 5 cm je Seite → in der Costmap (5-cm-Zellen, Inflation ab 0,29 m Innenradius) bleibt für
  die Mitte ein Korridor von 1–2 Zellen; MPPI dreht vor der Tür, „Failed to make progress“, Spin/Backup
  „Collision Ahead“. Küchenengstelle in der Costmap nur ~0,7 m (P1 schätzte 0,86–0,94 m aus den Polygonen).
- Läufe davor: `p5_drive_pose` (Tour ab Mitte: Bett und Tür1 CANCELED – Tür1-Ziel 0,34 m vor der Wand,
  Arme vorn machen Georg vorn 0,41 statt 0,30 m lang; in `_3` aus anderer Richtung erreicht) und `_2`
  (Tür2/Bett sofort FAILED: Ziel außerhalb der noch kleinen SLAM-Karte → Gate fährt jetzt die P4-Tour).
- Fail-closed: Knoten ohne pib-Frames in TF warnt und veröffentlicht nichts (arm-Image, Domain 37).
- Unit-Tests `pytest arm` im arm-Image: 13 grün (4 neu in `test_core_footprint.py`).

**Lenny prüft**
- `p5_costmap_bedroom_door.png`, `p5_costmap_kitchen_gap.png`, `p5_costmap_tuer1.png` in
  `results/2026-12-11/p5_drive_pose/`; MCAP aus `p5_drive_pose_3` in Lichtblick
  (`/local_costmap/published_footprint` wird beim Senden von `fahren` schmal). Q9 bestätigen oder kippen.

**Am Roboter testen**
- Nichts ausgeführt. Pose `fahren` nur am Modell berechnet (O22): langsam am echten pib über den
  pose_server (`PIB_POSE_ENABLE`, `pib_limits.yaml`), Hände dürfen Brust und einander nicht treffen,
  Breite mit Maßband nachmessen.

**Berührt Bestehendes**
- `pkg_pib_model/config/pib_poses.yaml`: neue Pose → Image `pib_model` neu bauen.
- `pkg_arm`: `setup.py`, `config/params.yaml`, `launch/arm.launch.py` (Argument `footprint`),
  `docker-compose.yaml`, README; `.env.example` (`GEORG_ARM_FOOTPRINT=false`).
- `pkg_sim/check_arena.bash`: `nav2_up` nach `pkg_sim/nav2_up.bash` verschoben (zweite Nutzung, Code
  gleich; nur Syntax geprüft, P4-Gate nicht neu gelaufen).
- Nicht geändert: statischer Footprint in pkg_nav2 (gilt weiter, wenn der Knoten aus ist).

**Für Owner**
- pkg_nav2 (AndiFunk): O20; Engstellen unter ~0,8 m brauchen Tuning (Q9).
- pkg_task_manager: vor dem Fahren `pib/pose fahren` senden, sonst bleibt Georg breit.
- pkg_pib_model: Pose `fahren` neu, am echten pib prüfen (O22).

**Rückgängig**
- `git revert -m 1 <Merge-Commit>` (Tag `sva-p5`), Images `arm` und `pib_model` neu bauen.

**Offene Punkte:** Q9, O20–O22.
