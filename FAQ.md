# FAQ – Lennys Fragen aus dem Review

Gesammelt während der Durchsicht; später zu einem kurzen FAQ verdichten (z. B. für die zentrale
README, I14). Pro Frage: kurze Antwort, Beleg im Repo.

## Schnittstellen

**Warum liegen alle eigenen Nachrichten zentral in `pkg_interfaces` und nicht im jeweiligen Paket?**
- Nachrichten erzeugt ROS nur in `ament_cmake`-Paketen; Georgs Pakete sind `ament_python` – jedes
  bräuchte ohnehin ein zweites Nachrichtenpaket.
- Eine Action hat zwei Seiten in zwei Containern (z. B. Gesten-Server und Taskmanager). Beide
  brauchen den kompilierten Typ. Läge er in einem Paket, müsste das andere ihn kopieren – Kopien
  laufen auseinander, dann verbindet ROS still nicht (alter Bug G1: FaceFollow-Client und -Server
  mit verschieden benannten Schnittstellen).
- Ein Ort für alle Verträge zwischen Paketen (AGENTS.md §3, §4). Darin pro Thema ein eigenes
  Nachrichtenpaket (`georg_gesture_msgs`, `georg_speech_msgs`, …) – das übliche ROS-Muster.
- Preis: ändert sich eine Nachricht, Base-Image und alle Images neu bauen (nav2 ~90 min).
- Beleg: Commit 010 `6a28a8c` – `projectctl.bash` gibt `pkg_interfaces` als Build-Kontext
  `interfaces` ans Base-Image, dessen Dockerfile kopiert es in den Workspace.

**Heißt das, jedes Paket kann mit jedem sprechen?**
- `pkg_interfaces` liefert nur die gemeinsame Sprache: jeder Container kennt alle eigenen Typen.
- Gesprochen wird zur Laufzeit über Topics, Dienste und Actions. Das klappt, wenn die Container im
  selben Docker-Netz (`pib-network`) und in derselben `ROS_DOMAIN_ID` sind (Sim 30, Roboter 0) und
  beide Seiten denselben Namen und Typ benutzen. Wer mit wem spricht, steht im Code der Nodes.
- Technisch könnte jedes Paket mit jedem reden; die Schichten L0–L5 sind eine Konvention. Echte
  Sperre nur bei der Bewegung: `twist_mux` blockiert, wenn das Lebenszeichen des Taskmanagers
  fehlt (P3).

**Warum stehen die Nav2-Nachrichten (`NavigateToPose`) nicht in `pkg_interfaces`?**
- Sie gehören Nav2 (`nav2_msgs`) und kommen fertig als apt-Paket `ros-jazzy-nav2-msgs`. Der
  Nav2-Container hat sie mit Nav2; der Taskmanager installiert sie im Dockerfile und nennt sie in
  `package.xml`. Beide Seiten: dieselbe Version aus derselben Quelle, keine Kopie.
- Faustregel (AGENTS.md §8): fremder Typ → dessen Paket installieren (`nav2_msgs`, `geometry_msgs`,
  `sensor_msgs`, `vision_msgs`, RAI); eigener Typ → `pkg_interfaces`.

**Was ist `geometry_msgs`, und wofür wird es gebraucht?**
- ROS-Standardpaket mit Typen für Geometrie: `Point` (x, y, z in m), `Quaternion` (Drehung), `Pose`
  (Ort + Ausrichtung), `PoseStamped` (+ Zeit und Koordinatensystem, z. B. Nav2-Fahrziel), `Twist`
  (Geschwindigkeit, `cmd_vel`), `TransformStamped` (TF, z. B. `map` → `odom`).
- `pkg_examples` empfängt die Objektposition als `Point`, darum steht es in `package.xml`.
- Standardtypen statt eigener, weil Nav2, SLAM, RViz, Lichtblick und RAI sie verstehen (AGENTS.md
  §8). Weitere: `sensor_msgs` (Lidar, Kamera, IMU), `nav_msgs` (Karte, Odometrie), `vision_msgs`
  (Erkennungen).

## Nodes

**Was macht `spin.py` (`spin_until_shutdown`)?**
- Startmotor jedes Nodes: `rclpy.init()` (ROS im Prozess starten) → Node aus der übergebenen
  Klasse erzeugen (erst nach `init` erlaubt, darum Klasse statt Objekt) → `rclpy.spin()`
  (Endlosschleife: wartet auf Nachrichten, Timer, Dienste und ruft die Callbacks auf).
- Strg+C / `docker stop` (SIGINT) → `KeyboardInterrupt` oder `ExternalShutdownException`: gewollt,
  kein Fehler, darum geschluckt. `finally` meldet den Node ab und fährt ROS herunter.
- Wichtig, weil Docker nach 5 s Gnadenfrist hart beendet (AGENTS.md §9); ein Node, der etwas
  bewegt, könnte dann keinen Stopp mehr senden (alter Bug T6, behoben in P3).
- Gibt es dreimal (`pkg_examples`, `pkg_pib_model`, `pkg_sim`) – N18: gemeinsames Paket.
- Beleg: `packages/pkg_examples/examples/examples/spin.py`, Commit 012 `6d7f37a`.

**Was ist der Unterschied zwischen Action-Server und Action-Client (Countdown-Beispiel)?**
- Server erledigt den Auftrag, Client gibt ihn in Auftrag. Bei Georg z. B. Nav2 = Server für
  „fahr dorthin“, Taskmanager = Client.
- Vertrag in `Countdown.action`, drei Teile: Ziel (`start`) – Ergebnis (`remaining`) –
  Zwischenstand (`remaining` pro Schritt).
- Server: `on_goal` nimmt an oder lehnt ab (1 ≤ start ≤ `max_start`), `on_cancel` nimmt Abbruch an,
  `on_execute` arbeitet: zählt, meldet Zwischenstand, wartet per Timer (nicht `sleep`, damit der
  Node ansprechbar bleibt), endet mit `succeed` oder `canceled`.
- Client: wartet auf den Server, schickt das Ziel, bestellt das Ergebnis, stellt optional einen
  Abbruch-Wecker, bekommt Zwischenstände und Ergebnis als Rückrufe – nie blockierend.
- Action statt Dienst, weil es dauert und abbrechbar sein muss; Dienst nur für Antworten < 1 s
  (AGENTS.md §8).
- Beleg: `packages/pkg_examples/examples/examples/countdown_{server,client}_node.py`, Commit 012.

## Paketaufbau und Docker

**Wie starte ich alles per Befehl, und wo steht das?**
- `./projectctl.bash` im Repo-Root: einmal `cp .env.example .env` (Karte, Kamera, Footprint …),
  dann `build sim` → `up sim` (Hintergrund, öffnet Lichtblick) → `status` / `logs` → `down`.
  Modi `mock | sim | real | replay`; `real` nur, wenn `/etc/georg/mode` `real` sagt.
- Steht nur im Skript (`./projectctl.bash help`) und im „Run“ jeder Paket-README. Die zentrale
  README hat keinen Startabschnitt (Abschnitt „Plan“ kündigt das Skript noch an) → PLAN Nr. 24.

**Warum steht überall `/georg/examples` (Namensraum)?**
- AGENTS.md §8: im Code nur relative Namen (`grasp_hand_selector`, `object_position`), die
  Launch-Datei setzt den Namensraum `/georg/<paket>` davor → `/georg/examples/object_position`.
  Zeigt den Besitzer, vermeidet Namenskollisionen, erlaubt denselben Code zweimal.
- `params.yaml` braucht den vollen Node-Namen: ROS ordnet Parameter-Blöcke danach zu. Stand dort
  nur `grasp_hand_selector:`, wurde die Datei still ignoriert und der Node lief mit dem
  eingebauten Standardwert. Alternative: `/**:` gilt für alle Nodes (so in `pkg_explore`).
- Bild: Namensraum = Straße, Node-Name = Hausnummer, `params.yaml` = Brief. Ohne Straße wird der
  Brief still weggeworfen. Den Namensraum gab es seit 012; 014 hat nur die Adresse im Brief ergänzt.
- Nur `pkg_examples` nutzt ihn. Die anderen Pakete sind älter als die Regel und nutzen die üblichen
  ROS-Namen (`/cmd_vel`, `/scan`, `/map`), die Nav2, slam_toolbox, RViz und Lichtblick erwarten.
  Umstellen geht nur für alle zugleich mit Remaps → offen (N13). Bei einem Roboter sind globale
  Standardnamen üblich; Namensräume braucht man v. a. bei mehreren Robotern im selben Netz.
- Beschluss 11.12.: kein `/georg`, keine Namensräume; eigene Kanäle beginnen mit ihrer Fähigkeit
  (`perception/…`, `examples/…`), ROS-Standard bleibt global (AGENTS.md §8). Gründe: gleicher
  Nutzen ohne Umleitungen und ohne stille Fehler, passt zum vorhandenen Code.
- Beleg: Commit 014 `e5f7e36` (Fix + Beweis in `check_container.bash`: Reichweite 0,42 kommt an).


**Was machen `package.xml`, `setup.py`, `setup.cfg`, `Dockerfile` und `docker-compose.yaml`?**
- Kette: Docker baut das Image (`Dockerfile`) → `rosdep` liest `package.xml` → `colcon` installiert
  über `setup.py`/`setup.cfg` → Compose startet den Container in Netz und Domain → Launch startet
  die Nodes.
- `package.xml` (für ROS): Name, Version, Lizenz, Maintainer (Pflicht); `exec_depend` = Laufzeit-
  Abhängigkeiten (daraus installiert `rosdep` die apt-Pakete), `test_depend`; `build_type`
  `ament_python` (Nachrichtenpakete: `ament_cmake`).
- `setup.py` (für Python/setuptools): installiert den Code, kopiert Nicht-Python-Dateien dorthin,
  wo ROS sucht (Marker `resource/<paket>`, `package.xml`, `config/`, `launch/`); `entry_points`
  machen aus jeder `main()` ein startbares Programm.
- `setup.cfg`: legt die Programme unter `lib/<paket>/` ab – dort sucht `ros2 run`/`ros2 launch`.
- `Dockerfile`: `FROM georg-ros:jazzy` (Base-Image mit Interfaces) → Paket kopieren → `rosdep
  install` → `colcon build` → Startbefehl `ros2 launch`. Jede Zeile eine zwischengespeicherte
  Schicht.
- `docker-compose.yaml`: Projekt `georg` (ersetzt den Stack-Container statt Kopie), Profil,
  Image-/Containername = Paketname, `pib-network`, `ROS_DOMAIN_ID` Pflicht (nie aus Versehen 0 =
  Roboter), `init`, `stop_signal: SIGINT`, `stop_grace_period: 5s` (AGENTS.md §9).
- Beleg: `packages/pkg_examples/` (Vorbild), Commit 012.

**Wie funktionieren die Profile (`sim`, `real`, …)?**
- Root-`compose.yaml` bindet per `include` die `docker-compose.yaml` aller Pakete ein; jeder Dienst
  nennt mit `profiles:` die Modi, in denen er läuft. `./projectctl.bash up sim` = `docker compose
  --profile sim …`.
- `sim`: Sim + Fahr-/Karten-/Nav-Stack + Taskmanager; `real`: dasselbe ohne Sim, mit `face_ui`;
  `mock`: Taskmanager mit Attrappen; `replay`: Aufnahme abspielen + SLAM; Einzelprofile `examples`,
  `eval`, `viz`, `explore_*` starten nur auf ausdrücklichen Aufruf.
- Eingeführt in Commit 033 `27c7d74`.

**Was ist `check_container.bash` (`pkg_examples`)?**
- Der Laufbeweis nach AGENTS.md §10: startet den Container abgeschottet (kein Netz, Domain 42),
  nimmt MCAP auf, prüft Topic (Position → `left`), Parameter (Reichweite 0,42 kommt an), Action
  (Countdown → `SUCCEEDED`, Abbruch nach 0,5 s → `canceled`) und sauberes Beenden nach
  `docker stop` (alle 3 Nodes). Ergebnis als JSON + MCAP unter `results/`.
- Beleg: Commit 014 `e5f7e36`, Lauf bestanden laut Commit 015.

## Sim

**Wie ist eine Welt-Datei (`pkg_slam/maps/*.yaml`) aufgebaut, und brauchen wir das Erzeuger-Skript?**
- `map:` Größe und Auflösung; `objects:` benannte Orte mit Position (`Sofa`, `Kuehlschrank` – daher
  kennt der Agent „Fahr zum Sofa“); `polygons:` Wände und Möbel, daraus baut die Sim die Hindernisse.
- Erzeugt einmal von einem KI-gebauten Skript (`pkg_sim/tools/build_world.py`, nur lokal, E4). Zum
  Betrieb nicht nötig: Sim, Taskmanager und Tests lesen nur die YAML; Weltvarianten für den
  Nachtlauf erzeugt `pkg_sim/georg_sim/worlds.py` (im Repo). Die YAML ist die Quelle.
- Beleg: Commit 020 `1b3b78c` (Import aus Burr).

**Was ist `floor_z` (P6, Splat-Kamera)?**
- Ein Gaussian-Splat-Scan hat ein eigenes Koordinatensystem, sein Boden liegt nicht bei z = 0.
  `floor_z` ist die Bodenhöhe im Splat [m]; die Kamera verschiebt die Szene darum, damit sie zur
  Karte (Boden z = 0) passt.
- `splat_world.py` baut daraus die 2D-Welt: Punkte nahe `floor_z` = Bodenfläche, Punkte darüber
  = Hindernisse → Welt-YAML (`Splat_library.yaml`).
- Beleg: `pkg_sim/georg_sim/georg_sim/splat.py`, `splat_world.py` (`4f57c5c`); Tour mit Regalen
  5/5 (`georg-p6/results/2026-12-12/splat_library_tour_shelves`). Läuft auf der GTX 1080 Ti:
  188 fps, 5 ms je Bild (`results/2026-12-11/p6_splat_preview/lab3/splat_timing.json`).

**Was lag auf `sva/p6-splats` und im Worktree `georg-p6`?**
- Commits (auch auf GitHub): `7007460` P6-Plan · `076c875` Sim-Image mit PyTorch + gsplat,
  an mit `GEORG_CAMERA=splat` (`compose.splat.yaml`, NVIDIA-GPU) · `8ea4490` Kameras rendern die
  Splat-Szene der Welt (`splat.py`, `mujoco_camera.py`, `check_splat.py`).
- Nicht committet: `floor_z` + `splat_world.py` (Welt aus dem Splat) und – ohne Bezug zu Splats –
  `pkg_viz` mit Containern `foxglove_bridge` + `lichtblick` (Browser, Layout-JSON) plus `projectctl`.
- 14.12.: beides committet, alles außer dem Plan-Commit per Cherry-Pick in `sim_vision_arm`
  (`23bffe6`, `e7a3b22`, `4f57c5c`, `0a28b1b`); der Plan steht in PLAN Nr. 11.

## Wahrnehmung

**Warum pinnen wir das pib-backend nicht einfach, damit unser YOLO-Modell auf der Kamera bleibt?**
- Die Kamera-Software des pib-backends hat YOLOv6 fest eingebaut (80 COCO-Klassennamen,
  Ausgangsnamen, `.blob`). Unser YOLOv8n hat 26 Klassen und ein anderes Archiv → ein einfacher
  Dateitausch wird abgelehnt oder beschriftet falsch. Deshalb baut unser Skript das Kamera-Image um.
- Das Problem ist kein pip-Paket, sondern das Docker-Image: Das Skript gibt dem Umbau **denselben
  Namen** wie dem Original (`…-ros-camera:develop`). Jedes `docker compose pull` holt das Original
  zurück und überschreibt ihn; `setup-pib.sh --models` setzt zusätzlich die `manifest.yaml` zurück.
- Pinnen hilft also, reicht allein aber nicht: Auch eine feste Version holt beim Pull das Original.
  Sauber wäre eigener Image-Name + feste Upstream-Version + gezieltes Update mit erneutem Skript.
  Weitere Wege (Änderung im pib-backend, YOLO auf dem Jetson) vergleicht der Bericht (ISSUES I27).
- Beleg: `pkg_object_detection/pib_backend/README.md` („Why a plain file swap does not work"),
  `install_into_pib_backend.sh` (`CAMERA_IMAGE`, `UPSTREAM_TAG`).

## Fahren

**Wie kommt ein Fahrbefehl zu den Rädern?**
- Joystick → `remote_control` → `joy_idle_filter` → `cmd_vel/teleop` (Priorität 100).
- Nav2: Controller → eigener Glätter (`velocity_smoother`) → `collision_monitor` → `cmd_vel/nav`
  (Priorität 10).
- `twist_mux` nimmt die Quelle mit der höchsten Priorität → `twist_limiter` (Grenzen 0,47 m/s,
  1,55 rad/s, 0,2 m/s²) → `/cmd_vel` → EduArt-Treiber `edu_robot` (Roboter) bzw. MuJoCo (Sim).
- Die Costmap liegt nicht auf diesem Weg; sie dient Nav2 nur zum Planen („wo darf ich hin“).
- Beleg: `pkg_drive/drive/launch/drive.launch.py`, `pkg_drive/drive/config/params.yaml`.

**Was macht `twist_mux`, und was sind die Sperren?**
- Mischt mehrere Quellen nach Priorität; eine Quelle ohne Nachricht seit 0,5 s fällt raus.
- Sperre `vel_locks/task_manager` (Priorität 50) = Herzschlag des Taskmanagers: 0,5 s still
  (Absturz, `docker stop`) → Nav2 gesperrt, der Joystick (100) fährt weiter.
- Ohne `twist_mux` würden sich Joystick und Nav2 gegenseitig überschreiben.
- Läuft pkg_drive nicht, kommt nichts an den Rädern an – Georg steht. So gewollt.

**Glätten wir doppelt, und bauen wir das um?** Für Nav2 ja (Nav2-Glätter + `twist_limiter`),
umbauen aber nein (14.12. entschieden).
- Die strengere Grenze (`twist_limiter`) gewinnt; der Joystick läuft nur durch den `twist_limiter`.
- Verworfen: Nav2s Glätter ersetzt den `twist_limiter` (Nav2 bräuchte ein eigenes Bringup) und
  `collision_monitor` hinter `twist_mux` (würde auch den Joystick bremsen – wir greifen nur ein,
  wenn es sein muss; ein ausgefallener Sensor würde Georg stilllegen).
- Der `collision_monitor` schützt deshalb nur Nav2-Fahrten.

**Was macht `joy_idle_filter` (bis 14.12. `twist_zero_unautorepeater`)?**
- `remote_control` sendet 20×/s, auch bei unberührtem Stick (dann Nullen). Mit Priorität 100
  würde der Joystick so Nav2 (10) dauerhaft blockieren.
- Der Filter lässt die erste Null durch (Georg hält an) und wirft jede weitere weg → nach 0,5 s
  gilt der Joystick in `twist_mux` als still, Nav2 kommt dran. Stick bewegt → Joystick wieder vorn.

**Wann sind die Motoren an, und wer schaltet sie ein?**
- Treiber `edu_robot`: 1 s ohne Befehl → Motoren aus (fest im Code). Einschalten nur über `set_mode`
  (Enable-Knopf am Joystick oder `twist_limiter`).
- `twist_limiter`: kein Befehl → nach 0,3 s bremsen, dann 10 s Nullen (`hold_zeros_s`, deckt z. B.
  Nav2-Planen ab), dann still → Motoren aus. Nächster Befehl → `set_mode`, ~0,5 s bis Georg fährt.
- Manuell abgeschaltet (Disable-Knopf, Motoren gehen aus, während der Limiter noch sendet) →
  der Limiter schaltet nie selbst ein, nur der Enable-Knopf. Ebenso beim Start: erst Enable drücken.
- Beleg: `pkg_drive/drive/drive/core.py` (`MotorGuard`, `keep_publishing`), `edu_robot`
  `robot.cpp` (`processWatchDogBarking`).

## Arm

**Wie funktioniert `pkg_body_kinematics` (bis 13.12. `pkg_arm`) genau?** Drei Teile, alle drei sind Kinematik des Arms:
```mermaid
flowchart LR
    G[Gehirn / Tests] -->|arm/check_reach · arm/move_to_pose| A
    subgraph A[arm_node]
        A1[Ziel per TF nach root] --> A2["core.solve: pib-sdk-IK<br/>Gelenkgrenzen = Motorgrenzen<br/>Neustart aus rest/zero"] --> A3[REACHABLE / TOO_FAR /<br/>JOINT_LIMIT / BEHIND_BODY]
    end
    A -->|nur Action: apply_joint_trajectory| M(Fake-Motoren / pib-backend)
    M -->|joint_states| A
    M -->|joint_states| P(pib_model) -->|/tf Arm-Frames| F
    F["arm_footprint 2 Hz<br/>Basis-Rechteck + jeder Frame unter<br/>pib_waist_link ± 0,04 m"] -->|local/global_costmap/footprint| N(Nav2)
    U[pib.urdf + pib_arms.srdf] --> R["reach_map.launch.py (auf Abruf)<br/>DLR reachability_map"] -->|arm/reach_map_right/_left| V(RViz / Lichtblick)
```
- Erreichbarkeit/Bewegen = inverse Kinematik; Footprint = Vorwärtskinematik (über TF von
  `pib_model`); Reach-Map = Arbeitsraum des Arms, einmalig berechnet.
- Beleg: `pkg_body_kinematics/body_kinematics/body_kinematics/arm_node.py`, `core.py`, `footprint_node.py`, `launch/reach_map.launch.py`.

**Geht `pkg_body_kinematics` nur in der Sim?** Heute ja, mit Absicht: der Container steht nur im Profil `sim`.
- Rechnen (Erreichbarkeit, Footprint) ginge am Roboter auch: es braucht nur `/tf` von `pib_model`,
  das auch in `real` mit den echten `joint_states` läuft.
- Bewegen ruft direkt `/apply_joint_trajectory` – am Roboter die echten Servos, ohne Sperre. Erst
  ein Weg über `pkg_pib_bridge` (Sperre `pose_enable` wie bei `pib/pose`) und das geprüfte
  Vorzeichen des linken Arms (O6) machen es robotertauglich.
- Beleg: `pkg_body_kinematics/docker-compose.yaml` (`profiles: [sim]`), `pib_bridge/pose_server.py`, PLAN Nr. 16.

**Nutzen wir MoveIt 2, und was hat das pib-backend für den Arm schon?**
- MoveIt 2 nur für die Reach-Map (DLR braucht eine kleine MoveIt-Config, `pib_arms.srdf`). Bewegt
  wird mit der pib-sdk-IK – derselben, die das pib-backend nutzt. Ein Ziel, Motoren fahren direkt
  hin, **ohne Kollisionsprüfung** (Tisch, eigener Körper).
- pib-backend (`ba7ea99`, 20.11.): `/apply_joint_trajectory` mit weichem Abfahren über
  Zwischenpunkte (`pib_motors/trajectory_executor.py`), gespeicherte Posen, IK im Web-Konsole-3D-Tab
  (`pib_api/flask/service/kinematics_service.py`), Hand-Teleoperation (`imitation/`). Kein
  Planer, keine Kollisionen, kein Greifen.
- Am Roboter: unsere Nodes → `pkg_pib_bridge` (Sperre) → `/apply_joint_trajectory`. Dieselbe
  Schnittstelle wie die Fake-Motoren, der Sim-Code läuft unverändert.
- Für Greifen fehlt ein Planer mit Kollisionen: MoveIt 2 (CPU, AGENTS.md §2) oder cuRobo (GPU,
  erst Thor). PLAN Nr. 17.

**Haben wir irgendwo eine Kollisionssperre?** Beim Fahren ja, beim Arm nein.
- Fahren: Nav2-Costmap plant um Hindernisse (Footprint mit Armen); Nav2 `collision_monitor`
  bremst vor Hindernissen (`FootprintApproach`, gibt `cmd_vel/nav` aus); `twist_mux` sperrt ohne
  Taskmanager. Die eigene Kollisionsvermeidung des EduArt-Treibers ist aus (`enable: false`).
- Arm: nur Motorgrenzen (`pkg_body_kinematics` `JOINT_LIMIT`, `pib_bridge` prüft Gelenkgrenzen) und das grobe
  `BEHIND_BODY` des pib-sdk. Kein Check gegen Tisch, Objekte, eigenen Körper oder anderen Arm.
- `pkg_safety` ist eine Freigabe (Bediener bestätigt), keine Kollisionssperre.
- Beleg: `nav2_params.yaml` (`collision_monitor`), `pkg_drive/drive/config/edu_robot.yaml`, `arm/core.py`.

**Können wir cuRobo nehmen?** Gewollt ja, aber nicht auf der GTX 1080 Ti (Pascal, sm_61).
- cuRobo V2: „NVIDIA GPU > Turing“; altes v0.7: „VOLTA or newer“ (nvlabs.github.io/curobo,
  Installation). Pascal fällt bei beiden raus. Geht auf Jetson Thor oder einem Rechner ab RTX 30xx.
- Brücke bis dahin: MoveIt 2 auf der CPU hinter derselben Action `arm/move_to_pose`; Gehirn und
  RAI merken den Tausch nicht. PLAN Nr. 9.

## RAI

**Wie soll RAI später den Arm benutzen – ein allgemeines „Pose“-Werkzeug oder mehrere?**
- Mehrere klar benannte Werkzeuge. Das LLM versteht nur Namen und Beschreibungen, keine
  Geometrie. RAI wählt (`grasp_object("Tasse")`), die Fähigkeit führt aus (Greifpose D(R,O),
  IK/cuRobo, Erreichbarkeit), pib-backend bzw. Fake-Motoren bewegen.
- Heute: Werkzeug `gesture(name)` mit `wave`, `offer_hand`, `rest`; `PibPose` (benannte Posen)
  ist die untere Ebene für Sim und Tests, RAI nutzt sie nicht.
- Beleg: `pkg_task_manager/.../agent_tools.py` (`TOOL_INTERFACES`, `gesture`), Commit 025
  `321102e`. Plan: ISSUES I11.
