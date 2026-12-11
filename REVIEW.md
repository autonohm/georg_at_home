# Review: Branch `sim_vision_arm`

Nur dieser Branch, wird vor dem Merge gelöscht. Auftrag: `PLAN.md`. Die Review des Vorgänger-Branches
liegt auf `taskmanager_rai` (`git show taskmanager_rai:REVIEW.md`, offene Punkte N1–N27).

## Übergabe

- Agent: Claude Code · Zeit: 2026-12-11 09:05 · Branch: `sim_vision_arm` (P1 gemergt, Tag `sva-p1`)
- Phase und Schritt: P1 fertig (Q5 ohne Antwort entschieden); P4-Arena-Builder in Arbeit auf `sva/p4-arena`
- Fertig: Images `perception` (P2) und `arm` (P3, mit reachability_map-Patch) gebaut
- Nächster Schritt: P2-Gate auf `sva/p2-yolo` (nach Merge von `sim_vision_arm`), dann P3-Gate;
  dazwischen P4: rote Möbel-Oberseiten im Render, Innenwände (Q4) in `Arena_AtHome.yaml`
- Annahmen: Brustkamera-Montage geschätzt (base_link +1,15 m, 29° nach unten), siehe O3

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
