# Plan: Sim als echte Welt – ganzer Georg, MuJoCo-Physik, Splat-Bild, austauschbar

> **Für Agenten:** Mit superpowers:subagent-driven-development oder superpowers:executing-plans
> Aufgabe für Aufgabe abarbeiten. Schritte als Checkboxen. Der RAI-Plan liegt in `git show 8dbf73e:PLAN.md`.

**Ziel.** Die Sim gaukelt die Realität vor: Georg mit Basis, Armen und Händen stößt an Möbel,
bleibt hängen, wirft eine Vase um – und die Kamera sieht sie fallen. Kein Paket merkt, ob Sim
oder Roboter läuft (AGENTS §1, oberste Regel).

**Grundsatz.** Eine Engine besitzt den ganzen Zustand der Welt (Georg, Möbel, Objekte). Alle
Sensoren – Lidar, Kameras, `sim_coordinates` – beobachten nur diesen Zustand.

**Aufbau.** `pkg_sim` aus Unterpaketen (AGENTS §4), je ein Container, Compose-Projekt `pkg_sim`:

```
packages/pkg_sim/
├── README.md, validate/      ← u. a. check_sim_contract: prüft jede Engine gegen den Vertrag
├── sim_worlds/               ← InteriorGS + SAGE-3D + Testkarten laden und bauen (heute: Dienst worlds)
├── sim_engine/mujoco/        ← ROS-Paket sim_engine_mujoco: Physik, Objekte, ersetzt Fahr-, Lidar- und Motortreiber
├── sim_cameras/              ← Kameraliste; Bild splat / engine / off
├── sim_perception/           ← GEORG_PERCEPTION=sim_coordinates (beobachtet sim/objects)
└── sim_pib_backend/          ← Fake-pib-Backend (Sprache, Audio)
```

**Beschlüsse (Lenny):** 11.12. Bild über `gaussian_renderer`, nicht ganz DISCOVERSE · 14.12.
InteriorGS, Daten nur lokal, Container lädt mit `HF_TOKEN`; Ziel echte Physik mit SAGE-3D ·
20.12. Molmo/THOR raus; sim2d raus, `simmj` → `mujoco`; Isaac unsicher, eher nicht – nichts dafür bauen, aber eine zweite Engine nur unter `sim_engine/` gegen denselben Vertrag, nie eine zweite Sim;
Splat nur als Umweg für MuJoCos schwaches Bild; Kameras modular; `GEORG_PERCEPTION=camera|sim_coordinates`;
Unterpakete; nur das Layout `sim.json` darf `sim/` nutzen; Bild-Modi `splat`/`engine`/`off`;
Nacht-Lauf (`pkg_eval/night.bash`) vorerst nicht anfassen.

**Einstellungen** (`.env`):

| Variable | Werte | Standard |
|---|---|---|
| `GEORG_SIMULATOR` | `mujoco` (einzige Engine) | `mujoco` |
| `GEORG_CAMERA` | `splat` (Splat aus `sim_cameras`), `engine` (Renderer der Engine), `off` (keine Bilder) | `splat` |
| `GEORG_CAMERAS` | Liste aus `sim_cameras/config/params.yaml` | `head,chest` (YOLO braucht Brust + Tiefe) |
| `GEORG_MAP` | `interiorgs/<szene>.yaml` oder Testkarte (Arena, Wohnung, Nav_Test) | `interiorgs/0744_841599.yaml` |
| `GEORG_PERCEPTION` | `camera`, `sim_coordinates` | `camera` |

Entfallen: `GEORG_CHEST_CAMERA`, Werte `sim2d`/`simmj`, `mujoco` (als Kamerawert), `world`.

**Versionen.** MuJoCo 3.16.0 · `gaussian_renderer==0.2.0` · `usd-core` (neu, pinnen) ·
`pib-rocks/pib-3d` Commit `081bbc3` (`urdf/pib.control.urdf`, 14,41 kg) · SAGE-3D Collision Mesh
(`spatialverse/SAGE-3D_Collision_Mesh`, CC-BY-NC-4.0).

## Offene Fragen an Lenny

- **Q1** Masse von Basis und Säule (ohne pib)? Bis dahin `base_mass_kg: 22.0`, `column_mass_kg: 8.0` (zusammen 30 kg).
- **Q2** Realistische Menschen: eigener Plan, wenn dieser steht.

## Feste Vorgaben

- **Vertrag einer Engine** = die Treiber-Schnittstellen des Roboters, gleiche Typen, Frames, Raten und QoS:
  - rein `cmd_vel` (Twist, wie `edu_robot`);
  - raus `odom/wheel` (ohne TF, `edu_robot` hat `publish_tf: false`), `lidar1/scan`, `lidar2/scan`
    (Frames `laser1_frame`/`laser2_frame`, **reliable** wie der Merger sie liest, `scan_policies: [0, 0]`), `clock`;
  - Motoren wie das pib-backend: Dienst `/apply_joint_trajectory` und `joint_states` (Motornamen, **gemessene** Winkel);
  - Sim-only: `sim/reset`, `sim/set_world`, `sim/world`, `sim/worlds`, `sim/set_pose`, `sim/ground_truth`,
    `sim/objects` (Pose **mit** Ausrichtung), `sim/set_object`.
- Die Engine veröffentlicht **nicht** `scan`, `merged_scan`, `odom` und TF `odom → base_footprint` (macht
  `pkg_slam`: Merger, rf2o) und bedient **nicht** `pib/pose` (macht `pkg_pib_bridge/pose_server.py` über `pkg_safety`).
- InteriorGS und SAGE-3D nur nicht-kommerziell, nie ins Repo oder Image; nur im Volume `georg_worlds` (früher `georg_interiorgs`).
- pib-3d ist AGPL: wie heute nur im Image herunterladen, nicht ins Repo kopieren.
- **Eine Sim, nicht zwei:** Braucht jemand eine andere Engine (z. B. Isaac), kommt sie als `sim_engine/<name>/` dazu und muss `check_sim_contract` bestehen; Welten (`sim_worlds`), Kameraliste und Topics bleiben geteilt. Isaac-Engine und -Image werden nicht gebaut (hier nur GTX 1080 Ti, Isaac braucht RTX); vorbereitet wird nur, was hier prüfbar ist (Aufgabe 11).
- `core`-Module ohne rclpy; Grenzen AGENTS §7; Zeit nur von der Node-Uhr.

## Review Focus

1. Georg startet in einem Möbel (Startpose, `sim/set_pose`) → `place` lehnt ab, MuJoCo explodiert nicht.
2. Keine Trajektorie kommt → Arme halten die Startpose `fahren`, keine NaN in `joint_states`.
3. `sim/reset` oder `sim/set_world` nach umgefallener Vase → alle Objekte wieder an ihrer Startpose.
4. Testkarte ohne SAGE-Datei (Arena.yaml) → Wände aus den Polygonen; `splat` fällt dort auf `engine` zurück, mit Log-Warnung.
5. Splat einer Tasse auf dem Tisch → Tischplatte bleibt im Hintergrund, Tasse ist nicht doppelt.

## Aufgaben

### 0: Machbarkeit (Spike, Wegwerf-Code im Scratchpad)
- [x] Wohnung 0744 laden; einen Tisch und eine `vase` in SAGE-3D finden; Ordner-ID (`0744_841599` → `841599`?),
      Prim-Namen ↔ `ins_id` in `labels.json` und Frame wie die `.ply` (Boden z ≈ 0) prüfen.
- [x] Beide mit `usd-core` als konvexe Meshes in MuJoCo; Vase per Stoß umwerfen.
- [x] Vase mit `cut_splat` aus dem Splat schneiden, mit `GSRendererMuJoCo` an den Körper hängen; Bild vor/nach dem Fall: Lage und Drehung passen, keine Tischreste.
- [x] Georgs Kollision aus Elenas 568 Kugeln (`ElenaSchnele/OSWS-Project`, `pib/pib_builder.py`; Code nutzen erlaubt,
      ihr Repo nie ändern – Commit pinnen) statt der 173 Meshes – Echtzeitfaktor beider Varianten vergleichen.
- [x] Messen: Echtzeitfaktor mit ganzer Wohnung, CPU, GPU-Speicher. **Befund hier im Plan eintragen; Lenny entscheidet, ob es weitergeht.**

**Befund (20.12., Bild `results/2026-12-20/spike_vase_splat_vs_engine.png`; Splat links, Engine rechts):**
- Datei `Collision_Mesh/841599/841599_collision.usd` (33 MB, `usd-core` 26.11), Ordner-ID = Zahl nach `_`. Z oben, 1 m/Einheit,
  **gleicher Frame** wie `labels.json` und `.ply` (Boden z ≈ 0). 102 Meshes unter `/Root`, Namen = Asset-IDs, **kein** `ins_id`;
  Zuordnung über Box-Überlappung (IoU > 0,5 bei 81 von 102).
- **Kleine Objekte haben kein eigenes Prim**, aber eigene Teile: Die Möbelhülle (Couchtisch + Tablett + Vase + Tasse) ist ein
  Mesh aus CoACD-Stücken der Original-Artist-Meshes. Je Zusammenhangskomponente ein Stück; ein Stück gehört zur **kleinsten**
  Label-Box, die seine Mitte enthält (Vase 2–4 Stücke, Box auf 3 mm wie das Label; Tasse 2, Buch 3).
  → Aufgabe 8: bewegliche Objekte = ihre eigenen SAGE-Stücke, kein Katalog nötig (Bild `spike_vase_sage_parts.png`:
  Form grob, aber richtige Größe und Lage). Artist-Meshes selbst gibt es nicht; `SAGE-3D_InteriorGS_usdz` enthält nur den Splat (NuRec).
- Physik: Couchtisch als 26 konvexe Teile (je Zusammenhangskomponente), Vase = GSO-Urne (32 konvexe Teile, 0,8 kg) auf
  Label-Größe. Stoß 0,3 m/s: Vase fällt vom Tisch, z −0,41 m, 151° gekippt, keine NaN.
- Splat: Lage und Drehung passen zum Engine-Bild. Die Blumen sind ein eigenes Label (`plant`, Box umschließt die Vase,
  gleiche Standhöhe) → gehören zum Objekt, sonst schweben sie. Offen: (1) unter der Vase bleibt ein dunkler Fleck – der
  Splat hat die Tischplatte dort nie gesehen (Loch, keine Vasenreste). Lösung: **Flicken** – Gaussians der Fläche aus einem
  Ring neben dem Objekt in dessen Grundfläche kopieren, einmal beim Bau der Welt. 3DGS-Inpainting (AuraFusion360, 3DGIC,
  Inpaint360GS) braucht Trainingsbilder und Diffusion – zu schwer. (2) Ornament mitgeschnitten → jeder Gaussian gehört zur
  **kleinsten** Label-Box, die ihn enthält (gleiche Regel wie die SAGE-Stücke).
- `gaussian_renderer` bewegt Objekte mit `torch.compile` → Triton läuft nicht auf der GTX 1080 Ti; im Image `TORCHDYNAMO_DISABLE=1`.
- Georg: `pib.control.urdf` lädt direkt in MuJoCo (GLB → OBJ), 48 Gelenke, 44,41 kg mit Basis. Position-Aktoren +
  Armature 0,01 (explizites PD → NaN nach 6 ms). **Selbstkollision an** (Lenny: wichtig): Körperpaare, die sich schon in der
  Nullpose berühren, per `exclude` raus (5 Paare). Arm quer zum Körper: Hand schlägt an Säule/Basis an, keine NaN.
  Echtzeitfaktor Wohnung 2,5 (ohne Selbstkollision 3,4).
- Elenas Kugeln (Commit `1f04ad1`): Link-Namen passen, aber nur 15 Links (Arme, Hände, Wurzel). Echtzeitfaktor
  (Ryzen 3800X, 1 Kern, dt 2 ms, Georg fährt ans Sofa und winkt): leere Welt 18,9 · Wohnung (4994 Hüllen) **Meshes 3,4,
  Kugeln 1,6**. → Kugeln bringen nichts, Meshes bleiben; Aufwand steckt in den vielen Wohnungs-Hüllen.
- Splat-Bild 640×480 in 10,6 ms, 1280×720 in 14,1 ms; GPU +556 MiB (ganze Wohnung + Vase).
- **Empfehlung:** weiter. Anpassen: Aufgabe 7 mit Selbstkollision + Nullpose-`exclude`, Aufgabe 8 Objekte aus ihren SAGE-Stücken, Aufgabe 9 Flicken + kleinste Box, Kugeln entfallen.

### 1: Vertrag und check_sim_contract
**Dateien:** neu `pkg_sim/sim_contract.yaml`, `pkg_sim/validate/check_sim_contract.{bash,py}`
- [x] Vertrag als Datei `sim_contract.yaml` (Topic, Typ, Frame, QoS, Rate, Richtung) – eine Quelle für Check und jede Engine.
- [x] Check prüft jede Zeile (Typ, Frame, QoS, Rate ± 20 %) und dass keines der „nicht“-Topics von der Engine kommt.
- [x] Gegen die heutige Sim laufen lassen: Liste der Brüche (`merged_scan`, `odom`, QoS, `pib/pose`) als erwartetes Rot festhalten.
      **Erwartetes Rot (20.12., 10 Brüche, `results/2026-12-20/sim_contract_today/`):** `lidar1/2/scan` best_effort statt
      reliable und 10 statt 15 Hz; `odom/wheel` 50 statt 10 Hz; Engine sendet `scan`, `merged_scan`, `odom`, `tf` und
      bedient `pib/pose` (`fake_pib_motors`). Engine heute = Nodes `georg_sim`, `sim_objects`, `fake_pib_motors`.
- [x] Commit `test(sim): contract check for simulator engines`.

### 2: Molmo und THOR raus
**Dateien:** löschen `georg_sim/{molmo,molmo_world,arena,arena_world,test_molmo,test_arena}.py`,
`config/arena_furniture.yaml`, `validate/check_molmo.bash`, `validate/check_arena*`,
`pkg_slam/maps/{Molmo_*,Arena_AtHome_thor}.yaml`; ändern `interiorgs.py`, `splat_world.py`
(`molmo.room_places`, `molmo.world_yaml`), `map_yaml.py`, `worlds.py`, compose, README.
- [x] `room_places` und `world_yaml` nach `map_yaml.py` holen (mit Tests). `World.scan` entfernen.
- [x] `pkg_object_detection/validate/check_object_detection.bash`, `pkg_body_kinematics/validate/check_drive_pose.bash` auf `interiorgs/0744_841599.yaml`.
- [x] Prüfen: `grep -rniE "molmo|thor" packages` leer; pytest im Image mit `MUJOCO_GL=egl` grün.
- [x] Commit `refactor(sim)!: drop MolmoSpaces and THOR worlds`. Lokal löschen nur nach Frage: `assets/molmo`, `pkg_sim/{config,tools,test}`, `georg_sim/test`.
      **Stand 20.12.:** grep mit Wortgrenzen leer (außer „Jetson Thor“); pytest 103/103 mit GPU. Die zwei umgestellten
      Sim-Checks sind **nicht** in der Sim gelaufen (`up`/`down sim` hätte den laufenden Stack gestoppt). Lokale Ordner noch da.

### 3: pkg_sim in Unterpakete
**Dateien:** `georg_sim/` nach der Baumansicht aufteilen (`git mv`); je Teil `package.xml`, `setup.py`,
`config/params.yaml`, `launch/`, `Dockerfile`; `pkg_sim/docker-compose.yaml` (`name: pkg_sim`);
`compose.yaml` (Include raus); `projectctl.bash`; `pkg_task_manager/docker-compose.yaml`.
- [x] Gemeinsames (`world.py`, `worlds.py`, `footprint.py`, Typen aus `core.py`) nach `sim_worlds`; die anderen importieren es.
- [x] Ein Volume `georg_worlds` gehört `sim_worlds`: `worlds/<name>/` (`world.yaml`, `splat.ply`, `collision.usd`, `scene.usda`) und `objects/<klasse>/` (`mesh.obj`, `splat.ply`, `object.yaml`); Engines und Kameras lesen es nur. Ersetzt `assets/` und `georg_interiorgs`; die Nav-Karte schreibt `sim_worlds` weiter nach `pkg_slam/maps/`. `sim_worlds` prüft beim Start, dass die gewählte Welt vollständig ist.
- [x] `sim_objects`-Code (`objects.py`, `objects_node.py`) in die Engine; `perception*.py` nach `sim_perception`.
- [x] Task-Manager: `depends_on: worlds` entfällt; `up sim` startet zuerst `pkg_sim` und wartet, bis `sim_worlds` fertig ist.
- [x] Prüfen: `docker compose -p pkg_sim ps` zeigt `sim_worlds`, `sim_engine_mujoco`, `sim_cameras`, `sim_perception`, `sim_pib_backend`; `validate/check_tour.bash` grün.
- [x] Commit `refactor(sim): split into sub-packages, own compose project`.
  Stand 20.12.: Commits 872ffc3, 17dbcd7. `mjcf.py` liegt in `sim_worlds` (Engine und Kameras nutzen es). Jedes Teil-Image baut auf `georg-ros:jazzy`, Code zuletzt (Code-Änderung ≈ 45 s). `sim_perception` startet nur mit `GEORG_PERCEPTION=world`. Tour 5/5: `results/2026-12-20/tour_pkg_sim_split_clean/p2_arena_tour.mcap`. Der rote Lauf `tour_pkg_sim_split/` zeigt: `check_tour` startet nicht von einem sauberen Stack (alte nav2/slam). Volume `georg_worlds` (34e1e1a): `worlds/<name>/` mit `splat.ply`, `collision.usd`, InteriorGS-Quellen; Daten kopiert, `georg_interiorgs` und `georg-p6` unangetastet. `world.yaml` = weiter die Karte in `pkg_slam/maps`; `objects/` und `scene.usda` kommen mit Aufgabe 8.

### 4: Nur noch Treiber ersetzen
**Dateien:** Engine (Lidar, Odometrie), `pkg_slam/config/{pkg_slam,slam,lidars}.launch.py`, `pkg_pib_bridge` (`pose_server` auch in der Sim),
`sim_perception` (`world` → `sim_coordinates`), `pkg_viz/config/layouts/*.json`, `.env.example`
- [x] Engine veröffentlicht nur den Vertrag, Lidar reliable; `pkg_slam`: `sim_mode` schaltet nur die zwei `sick_generic_caller` ab.
- [x] `pib/pose` kommt in der Sim aus `pkg_pib_bridge` wie am Roboter; die Engine bedient `/apply_joint_trajectory` dort, wo es das pib-backend tut.
- [x] Layouts: `sim/` nur noch in `sim.json`; `teleop`, `nav`, `agent`, `lichtblick_layout` ohne `sim/`.
- [x] Prüfen: `check_sim_contract` und `check_tour.bash` grün. Commits `fix(sim)!: sim replaces only the drivers`, `fix(slam)`, `fix(pib_bridge)`, `fix(viz)`.
  Stand 21.12.: Vertrag 0 Brüche (`results/2026-12-20/sim_contract_drivers_only`), Tour 5/5
  (`results/2026-12-20/tour_turn_rate/p2_arena_tour.mcap`), Fähigkeiten 11/11
  (`results/2026-12-20/capabilities_turn_rate/p4_capabilities.mcap`). Karte = Welt über die Startmarke
  (`slam/start_pose` → rf2o, Lenny). Nav2: `odom_topic /odom/lidar`, `wz_max 0.3` (pkg_drive bremst Drehungen
  mit 0.2 rad/s², bei 1.9 rad/s drehte Georg 42° über das Ziel), Nav2 wartet auf `odom/lidar`. `pib/pose` aus
  `fake_pib_motors` schon hier entfernt (aus Aufgabe 5); `/apply_joint_trajectory` bedienen bis Aufgabe 7 die
  Fake-Motoren. Nachtlauf (`sim/set_world` im laufenden Stack) bricht: rf2o startet nach dem Teleport nicht neu.

### 5: pkg_pib_model aufräumen
**Dateien:** `fake_motors_node.py`, `model_node.py`, `mapping.py`, `convert.py`, `test_core.py`, README
- [x] Fake-Motoren nur noch als Treiber-Ersatz: `/apply_joint_trajectory` und `joint_states`; ~~die Action `pib/pose` raus~~ (schon in Aufgabe 4); Topic `fake_motors/command` raus (kein Sender).
- [x] Fix: ein Auftrag mit unbekanntem Motor wird **ganz** abgelehnt, kein Motor bewegt sich (`_set_targets` prüft erst, setzt dann). Test: Auftrag Kopf + unbekannter Motor → Kopfziel unverändert.
- [x] Fix: `pib/joint_states` erst nach der ersten Motornachricht, Zeitstempel aus ihr. Test: ohne Motordaten keine Nachricht.
- [x] Toter Code raus: `Mapping.by_joint`, Weiterreichen von `triangle_count`/`zero_pose_bounds` in `convert.py` (bzw. ganz, wenn sonst ungenutzt). `view_urdf.rviz` nur nach Frage.
- [x] Nachweis: `results/2026-12-20/pib_model_rejected_target_moves.mcap` zeigt den Fehler; nach dem Fix denselben Lauf als `pib_model_rejected_target_stays.mcap`.
- [x] Commits `fix(pib_model): reject whole trajectory with unknown motors`, `fix(pib_model): no joint states without motor data`, `refactor(pib_model): fake motors replace only the driver`.
  Stand 21.12.: Commits 85a59dc, 909de90 (Fixes in einem Commit, berühren dieselben Zeilen). `MotorTargets`/`MotorPositions`
  in `mapping.py`. Zeitstempel von `pib/joint_states` bleibt die Node-Uhr (Timer wiederholt den Stand; alter Stempel = alte TF).
  Nachweis `results/2026-12-20/pib_model_rejected_target_stays.mcap` (Kopf bleibt 0, Antwort false); Stack:
  `results/2026-12-21/capabilities_pib_model_cleanup` 11/11. `glb_bounds` jetzt ohne Nutzer (gemeldet, nicht gelöscht).

### 6: Physik-Modell von Georg (pkg_pib_model)
**Dateien:** `Dockerfile` (pib-3d bei `081bbc3`), `description.py`, `config/params.yaml`, `test_core.py`
**Liefert:** `add_base_physics(urdf: str, parts: dict[str, Box], masses_kg: dict[str, float]) -> str`; Volume
`georg_robot_model` mit `georg_physics.urdf` + Meshes als OBJ (GLB → OBJ mit `trimesh` beim Build).
- [x] Test: Gelenknamen von `pib.control.urdf` = Namen in `mapping.json`.
- [x] Test: `base_link` Box 0,50 × 0,40 × 0,09 m mit `base_mass_kg`, `leg_bottom_link` 0,25 × 0,20 × 0,85 m mit `column_mass_kg` (getrennt, damit der Schwerpunkt stimmt).
- [x] Commit `feat(pib_model): physics model with masses and collisions`.
  Stand 21.12.: `pib_model/physics.py` (statt `description.py`, eigenes Thema). MuJoCo lädt `georg_physics.urdf`: 62 Körper,
  48 Gelenke, 44,41 kg. Räder fest (Basis fährt über Planargelenke), Georgs eigene Meshes raus (Boxen). Volume füllt der
  Container `pib_model` beim Start; Engine liest es nur.

### 7: MuJoCo-Engine mit ganzem Georg
**Dateien:** `sim_engine/mujoco/…/robot_mjcf.py`, `mujoco_world.py` (aus `mujoco_base.py`), `mujoco_node.py` (aus `simmj_node.py`), Tests
**Liefert:** `robot_spec(urdf_path: str, mapping: dict, limits: dict[str, tuple[float, float]]) -> mujoco.MjSpec`; `MuJoCoWorld(robot: MjSpec, world: MjSpec)` mit `place`, `step`, `rays`, `reset`.
- [x] Wurzel `x`, `y`, `yaw` mit Velocity-Aktoren; **26 Position-Aktoren** für die Motoren aus `mapping.json` (Grenzen `pib_limits.yaml`), **20 gekoppelte Gelenke** als `equality joint` zum Knöchel (Faktor aus `mapping.json`), **2 passive** ohne Aktor; Lidar-Sites an `laser1_frame`/`laser2_frame`.
- [x] `/apply_joint_trajectory` fährt die Aktoren; `joint_states` gibt die gemessenen Motorwinkel aus; `fake_pib_motors` startet in der Sim nicht mehr.
- [x] Tests: 26 Aktoren, 20 Kopplungen; Masse = 14,41 kg + 30 kg (± 1 %); 2 s ohne Befehl → Basis < 1 cm; Arm gegen Kasten bleibt vor dem Ziel stehen (Review Focus 2).
- [x] Commit `feat(sim): MuJoCo engine simulates the whole Georg`.

### 8: Wohnung aus SAGE-3D mit beweglichen Objekten
**Dateien:** `sim_worlds/…/sage_world.py` + Test; `interiorgs_world.py` (`prepare` lädt `{id}_collision.usd`); `config/params.yaml`
**Liefert:** `world_spec(usd_path: str, labels: list[dict], movable_mass_kg: dict[str, float]) -> mujoco.MjSpec`
- [x] (entfällt nach Befund Aufgabe 0: Objekte aus ihren SAGE-Stücken, Ledger) Objektkatalog `sim_worlds/config/objects.yaml`, je Klasse eine Zeile (Quelle, z. B. GSO-Modell; `mass_kg`); `sim_worlds` lädt fehlende Klassen beim Start nach `georg_worlds/objects/` und macht den Splat mit Mesh2Splat – neuer Objekttyp = eine Zeile, kein Image-Bau. Die GSO-Liste im Dockerfile entfällt.
- [x] Nach Befund aus Aufgabe 0. Feste Körper statisch; frei: `vase: 0.8`, `ornament: 0.5`, `cup: 0.3`, `bowl: 0.3`, `bottle: 0.4`, `book: 0.4`, `apple: 0.2`, `banana: 0.15`.
- [x] `sim/objects` mit voller Pose (Ausrichtung aus `xquat`, nicht mehr `w = 1` wie `object_msgs.py:59`); `reset` stellt alle zurück (Review Focus 3).
- [x] Test: kleine USDA mit zwei Hüllen → ein statischer, ein freier Körper; der freie liegt nach 1 s auf dem Boden, gekippt → Quaternion ≠ Einheit.
- [x] Commit `feat(sim): SAGE-3D world with movable objects`.

### 9: Kameras modular, Splat pro Objekt
**Dateien:** `sim_cameras/…/camera_node.py` (aufteilen, `__init__` < 30 Anweisungen), `object_splats.py` + Test, `config/params.yaml`
- [x] Kameraliste: je Kamera `frame`, `width`, `height`, `hfov_deg`, `depth`, Topics wie die echten Treiber (`oak/rgb/...`, `chest_camera/...`); `GEORG_CAMERAS` wählt aus.
- [x] (Georg selbst noch nicht im Bild: offen, Ledger) Szene aus Topics: Georg aus `tf` + `joint_states`, Objekte aus `sim/objects` (mit Drehung) – gleich für jede Engine.
- [x] `splat`: `GSRendererMuJoCo` mit Hintergrund + `cut_splat(ply: str, boxes: dict[str, list[Point3]], margin_m: float) -> tuple[str, dict[str, str]]`; `engine`: MuJoCo-Renderer; `off`: keine Kamera-Nodes.
- [x] Test: Tasse auf Tisch – Tischplatte bleibt im Hintergrund (Review Focus 5). Commit `feat(sim): modular cameras, objects as splats`.

### 10: Standard umstellen, sim2d löschen, Nachweis
**Dateien:** compose, `.env.example`, `projectctl.bash`, README (`scripts/update_readme_diagram.py`), `validate/check_physics.{bash,py}`; löschen `sim2d_node.py`, `PlanarBase`, `robot_radius_m`
- [ ] Alle `validate/`-Checks im Repo laufen mit `GEORG_SIMULATOR=mujoco` grün; erst dann sim2d löschen.
- [ ] `check_physics`: Georg fährt in 0744 gegen eine `vase` → ihr z sinkt um > 0,2 m und sie liegt gekippt; Pose `arm_hoch` → gemessene `joint_states` erreichen sie; Kamerabild davor/danach als PNG.
- [ ] Aufnahme `results/<datum>/sim_vase_falls.mcap`. `pre-commit run --files <geänderte Dateien>`.
- [ ] Commit `feat(sim)!: MuJoCo is the only engine`.

### 11: Bereit für eine zweite Engine (Isaac morgen anschließbar, Engine selbst nicht gebaut)
**Ziel:** Wer Isaac anschließt, schreibt nur `sim_engine/isaac/` (Image, Bridge, Node) – alles andere steht.
**Dateien:** `sim_worlds/…/usd_scene.py` + Test, `sim_cameras` (Bild-Weg `relay`), `pkg_sim/docker-compose.yaml`, `pkg_sim/README.md`
- [ ] Recherche zuerst (AGENTS §2): eigenständiger URDF→USD-Konverter ohne Isaac (z. B. `newton-physics/urdf-usd-converter`)? Entscheidung in den Commit.
- [ ] `sim_worlds` schreibt je Wohnung zusätzlich `<szene>.usda`: Hintergrund als `ParticleField3DGaussianSplat` (`py3dgsPlyToUsd.py` aus OpenUSD), SAGE-Kollisionen, bewegliche Objekte mit Masse (gleiche Liste wie Aufgabe 8) und ihr Splat als Kind des Körpers.
- [ ] Georg als USD aus `georg_physics.urdf` (26 Motoren, 20 Kopplungen, 2 passiv), nur wenn die Recherche einen Konverter ohne Isaac findet.
- [ ] `sim_cameras`: Bild-Weg `relay` leitet `<engine>/<kamera>/…` auf die Treiber-Topics weiter (für eine Engine, die selbst rendert).
- [ ] Engine-Wahl in compose: jede Engine ein Dienst mit `profiles: [<engine>]`; `projectctl` aktiviert das Profil aus `GEORG_SIMULATOR`; die anderen Dienste kennen keine Engine. Test: `GEORG_SIMULATOR=foo` → klare Fehlermeldung „kein Dienst für Engine foo“.
- [ ] Jede Engine liest Welt (`sim_worlds`), Georg-Modell (Volume `georg_robot_model`) und `sim_contract.yaml` – nichts davon in der Engine selbst.
- [ ] Tests mit `usd-core`: Szene öffnet, Prims für Splat, Kollisionen und jedes bewegliche Objekt vorhanden, Massen gesetzt; `relay` gibt ein Testbild unverändert weiter.
- [ ] README: wie eine zweite Engine anzuschließen ist – eine Zeile unter Run. Status ehrlich: „nicht mit Isaac geprüft“.
- [ ] Commit `feat(sim): engine-neutral USD scenes and camera relay`.
