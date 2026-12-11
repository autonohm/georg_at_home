# Issues – Lennys Punkte für den neuen Plan

Zielbild für den Wochenend-Lauf: realistische Sim, unsere YOLO-Modelle laufen darin, Costmaps werden
aus der Wahrnehmung befüllt, RAI richtig genutzt (inkl. VLM) –
rund 90 % der Vision stehen.

Quellen zum Anschauen (Referenz, keine Vorgabe): Lennys Roadmap-Präsentation vom 10.12.2026 und das
Team-Board `orgs/autonohm/projects/1` mit 50 Issues (35 offen). Passende Issue-Nummern stehen in
Klammern.

## Sim
- I1 · MuJoCo-Sim deutlich realistischer: realistische Wohnumgebungen aus einem fertigen Paket
  (RoboCasa, `robocasa/robocasa`, baut auf robosuite auf; dazu gemerkt: mujoco_menagerie,
  YCB_sim, mujoco-ycb-dataset, mujoco_scanned_objects, mesh_process). Bisher Arena als 2D-Fahrsim mit
  gerendertem Kamerabild.
- I1a · Licht, Texturen und Objekte zufällig variieren (Domain Randomization), damit YOLO nicht nur
  bei einem Licht funktioniert. Neue MuJoCo-Lichteinstellungen nutzen; MuJoCos neuer
  Filament-Renderer (PBR) später prüfen, RoboCasa reicht vermutlich.
- I1b · Ganz hinten im Plan: unsere @Home-Arena in RoboCasa nachbauen. Grundriss, Orte und Möbel gibt
  es schon (`pkg_slam/maps/Arena_AtHome.yaml`), nur schlicht – in RoboCasa-Optik wäre sie top.
  Die YAML ist die Quelle; das alte Erzeuger-Skript (`pkg_sim/tools/`, nur lokal, E4) wird nicht
  gebraucht. Kopfzeile „edit the script, not this file“ aus den Welt-Dateien entfernen.

## Wahrnehmung
- I2 · Unsere YOLO-Modelle direkt auf Sim-Bildern laufen lassen, statt der Weltinformation der Sim.
  Bsp.: Karte erkunden, dann etwas finden und damit arbeiten.
- I3 · Erkannte Objekte an RAI geben bzw. in Costmap / SLAM-Karte eintragen (#48, #49,
  #57).
- I4 · → in I5 (VLM gehört zu RAI).
- I22 · Body Pose Estimation: Körperhaltung von Personen erkennen (#44).
- I23 · RGB-D-Kamera in der Brust schon jetzt einplanen (Tiefe für Objektpositionen und Greifen).
  Am echten Roboter ein eigenes Thema wie I27: welche Kamera, welcher Treiber, wo läuft YOLO.
- I27 · Eigene YOLO-Modelle auf der OAK-D Lite: Die Kamera-Software des pib-backends hat YOLOv6
  (80 COCO-Klassen) fest eingebaut; unser Modell kommt nur über `install_into_pib_backend.sh`
  hinein und ist nach jedem pib-backend-Update weg. Frage: Warum nicht einfach die Version pinnen
  und gezielt updaten? Bericht mit Optionen und Empfehlung.

## RAI und Taskmanager
- I5 · RAI-Sachen nicht richtig übernommen: wir nutzen RAI, aber kaum die dafür vorgesehenen
  Integrationen – Eigenbau statt RAI-Werkzeuge. Dazu VLM: Qwen auch für Bilder (ex I4).
- I6 · Wie steuern wir Taskmanager / RAI? Heute über ROS-Dienste; das Burr-Panel liegt im alten
  Branch. Welche Bedienung brauchen wir in Lichtblick?
- I24 · Bleiben feste Missionen und RAI-Modus gleichrangig, oder wird RAI der Hauptweg?
- I7 · Taskmanager-Struktur verschachtelt (`pkg_task_manager/georg_task_manager/…`) – geht das
  besser? Gilt gefühlt für fast alle Pakete → Ordnerregel in AGENTS.md §4 (`pkg_x/x/x`)
  überdenken.

## Navigation
- I8 · Sensorfusion: Rad-Odometrie mit Lidar-Odometrie (+ IMU am Roboter) fusionieren (#19).
  Dafür sollte es ein fertiges Paket geben – vermutlich `robot_localization` (EKF), laut P9 schon
  im nav2-Image.
- I9 · Exploration: Plan (P9) passt grundsätzlich. Reihenfolge in P9 klären: Exploration,
  gespeicherte Karte, Sensorfusion, Hindernisse aus Tiefendaten.

## Arm und Greifen
- I10 · Inverse Kinematik / Armplanung mit cuRobo V2 statt MoveIt 2, Greifposen aus D(R,O) mit
  Live-RGB-D (Roadmap; #42, #43). Hinweis: cuRobo braucht vermutlich eine GPU ab Volta – 1080 Ti
  zu alt, Jetson Thor ok; prüfen.
  - Zuerst das pib-backend nach IK und Armplanung durchsuchen; nur wenn dort nichts ist, cuRobo.
  - Frage: Bietet cuRobo Planer wie STOMP oder RRT* fertig an?
  - Erreichbarkeit: `DLR-MO/reachability_map` oder REACH (`reach_ros2`) – lieber das erste, ggf.
    beide einplanen. Ziel: in Lichtblick / RViz jederzeit sehen, was Georg gerade erreichen kann, und RAI
    mitteilen, ob ein Objekt schon in Greifweite ist.
- I11 · Inverse Kinematik und RAI gemeinsam testen. Prinzip: RAI wählt nur Fähigkeiten mit klarem
  Namen (`grasp_object`, `place_object`, `hand_over`, `point_at`), die Fähigkeit macht Greifpose, IK
  und Bahn; Erreichbarkeit kommt als Antwort zurück („außer Reichweite, näher heranfahren“). Erst
  RAIs eigene Manipulations-Werkzeuge prüfen (I5). Heute: ein Werkzeug `gesture` (wave, offer_hand,
  rest); `PibPose` nutzt RAI nicht. Zeitpunkt: nach Autonomie und Wahrnehmung.

## Abnahme und Auswertung
- I12 · RAX (`robot-agent-exploration/rax`, Paper „Scaling Online Exploration for Robot Agents“):
  Coding-Agent baut sich wiederverwendbare Python-Skills für den Roboter. Anschauen, was wir für
  AGENTS.md lernen: Validieren, Testen, Aufbau, Darstellung der Ergebnisse.
- I13 · Ergebnisse: MCAPs gut, aber kein Video – Läufe sollen sich ansehen lassen. Welche Läufe
  brauchen MCAP und Video, welche Regel kommt in AGENTS.md? Missionen gegen Agent auf denselben
  Seeds vergleichen (N26)?

## Sicherheit
- I25 · Bedienerfreigabe für RAI-Fahrten am echten Roboter fehlt (N21): welche Fahrten brauchen
  Zustimmung, wer gibt sie, wie reagiert Georg bei einem Modellfehler?

## Repo und Team
- I26 · Was muss vor dem Merge nach `main` fertig sein? Wann Jetson Thor?
- I14 · Zentrale README fürs ganze Repo; die jetzige nicht löschen. Steht noch in keinem Plan; die
  heutige `README.md` (63 Zeilen, Stand vor dem Branch) bleibt. Vision: ein zentraler Baum, der alles
  auf einen Blick erklärt; in jeden Teil kann man hineinklicken, um mehr zu erfahren.
- I15 · GitHub Project Board und Issues lesen; `gh` fehlt (`sudo apt install gh`, `gh auth login`,
  `gh auth refresh -s read:project`).
- I16 · Gemerkte (starred) Repos: öffentlich lesbar, 14 Stück, Sim-Repos bei I1 eingetragen.
  RAX ist nicht darunter, siehe I12.
- I17 · KI-Hinweise in Commits: neue Commits ohne; ob die alten umgeschrieben werden, entscheidet
  Lenny beim Merge nach `main` (Squash-Nachricht oder Rewrite).

## Agent-Lauf
- I18 · Watchdog / Neustart zu aggressiv: Windows-Aufgabe „Georg Agent-Waechter“ (alle 15 min)
  startet georg-relay neu, sobald es fehlt – auch nach bewusstem Stopp (10.12. 22:10 und 23:25).
  Braucht einen Pause-Schalter. Aufgabe ist gerade deaktiviert.
- I19 · Wechsel Claude → Codex klappt nicht zuverlässig: laut `.tasuki/session.json` nur ein
  Wechsel (08.12. 20:57–23:02), seitdem keiner. Prüfen, warum (`switch_threshold: 100`?).
- I20 · Agent hing 10.12. 17:25–19:10 an einer Bestätigung, ohne dass es jemand gemerkt hat.
  **Beschluss:** Wichtige Entscheidungen (Architektur, Paketwahl wie RAI-Integration vs. Eigenbau,
  Abweichung vom Plan, schwer Umkehrbares) fragt der Agent per Push in Lennys Claude-App (Remote
  Control). Bis zur Antwort macht er mit unabhängigen Schritten weiter; gibt es keine, wartet er
  höchstens ~30 min und nimmt dann seine Empfehlung, markiert für den Review. Kleine Entscheidungen
  trifft er selbst und notiert sie unter Offene Punkte. Codex kann nicht in die Claude-App pushen → notiert
  wichtige Fragen unter Offene Punkte; Claude liest sie nach dem Rückwechsel zuerst und pusht sie.
  Wächter: Dialoge genauer erkennen (kein Fehlalarm bei beliebigem „Allow“).
- I21 · Abgebrochener Lauf `results/2026-12-10/p9_explore_frontier` (nur Logs) – im Plan als
  abgebrochen vermerken, nicht löschen. **Erledigt:** REVIEW.md N27 und Übergabe-Block.
