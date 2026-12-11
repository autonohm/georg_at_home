# Review: Branch `sim_vision_arm`

Nur dieser Branch, wird vor dem Merge gelöscht. Auftrag: `PLAN.md`. Die Review des Vorgänger-Branches
liegt auf `taskmanager_rai` (`git show taskmanager_rai:REVIEW.md`, offene Punkte N1–N27).

## Übergabe

- Agent: Claude Code · Zeit: 2026-12-11 04:45 · Branch: `sva/p1-sim` (von `sim_vision_arm`)
- Phase und Schritt: P1 – Welten `Molmo_val_10_s1/s2` committet (pkg_slam/maps)
- Fertig: Assets per `fetch` (SHA-256 geprüft), Download/Entpacken in `shards.py` (200-Zeilen-Grenze)
- Nächster Schritt: `sim`-Image neu bauen (läuft, ~30 min: neue pip-Zeile baut rosdep-Schicht neu),
  dann Gate `packages/pkg_sim/check_molmo.bash results/2026-12-11/p1_molmo`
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
| Q4 | P4-Arena: `Competition_Arena_AtHome.usdc` (und `generated/`) liegen nicht auf dieser Maschine; `Arena_AtHome.yaml` hat nur Möbel-Grundrisse und die Außenbox, **keine Innenwände** (auch heute in `sim2d` nicht). Bitte USD nach `pkg_sim/assets/arena/` legen? Sonst Wände aus Türen/Möbeln schätzen und in die YAML schreiben (als Annahme markiert). Push an Lenny 2026-12-11 | offen | P4 |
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
