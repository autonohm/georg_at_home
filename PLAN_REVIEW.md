# Georg · Gemeinsame Commit-Durchsicht und Folgeplan

168 Commits `f94bc5d`..`0c290a3` (Tags `rai-p0`–`rai-p8`), danach P9 (`c798e37`, `5959177`).

## Ablauf

1. Zuerst [ISSUES.md](ISSUES.md) durchgehen, damit klar ist, wohin Georg auf Dauer soll. Beschlüsse stehen dort.
2. Danach alle Commits chronologisch von unten (P0) nach oben. Pro Phase: erst die beteiligten Pakete erklären, dann die Commits, dann den REVIEW-Abschnitt mit Nachweisen und offenen Punkten. Pro Commit entscheiden wir: **behalten**, **ändern**, **entfernen** oder **vertagen**. Aus konkreten Änderungen entsteht direkt ein Arbeitspunkt mit Commit, Paket und Abnahmekriterium. Das Häkchen dokumentiert die Entscheidung. P9 (in Arbeit) kommt zuletzt.
3. Änderungen erst als Diff zeigen, nach OK ein Commit pro Thema.
4. Am Ende: neuer Plan für den Wochenend-Lauf.

**Ab P2 (Lenny, 11.12.): nicht mehr jeden Commit, sondern nach Priorität.** Doku-Commits überspringen.
Fremde Pakete: Taskmanager, `pkg_examples`, `pkg_slam`, `pkg_nav2` sind ok.

1. Fremde Pakete prüfen: `pkg_face_ui`, `pkg_urdf`, `pkg_drive`
2. Sicherheit: 053 `5b6578f`, 064 `879452b`, 122 `db2568c`
3. Verdächtiger Fix: 046 `e1bee2e`
4. Sim: 031 `7eb6cac`
5. Auswertung: 160 `e9542f9`, 161 `b3d25f4`
6. RAI: 125 `5627f6c`, 128 `6241963`, 129 `27b125b`
7. Später: Wahrnehmung (138, 141), Exploration `c798e37`

## Beschlossener Folgeplan

Hier sammeln wir beschlossene Änderungen in der Form **Commit → Änderung → Abnahme**.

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

## Commit-Liste

### P0 · Bestandsaufnahme (4 Commits)

- [x] 001 `3309c25` docs(rai): add the work plan for branch taskmanager_rai → behalten
- [x] 002 `b2c98e0` docs(rai): inventory of integrate/pib-backend and Burr templates → behalten
- [x] 003 `dc2e831` docs: decisions and open issues for taskmanager_rai → behalten
- [x] 004 `74472a3` docs(rai): changelog and status after P0 → behalten

### P1 · Standards (13 Commits)

- [x] 005 `2c2f9a0` chore(standards): move georg-code-standards into the repo root → behalten
- [x] 006 `13a125a` chore(standards): merge the standards .gitignore into the root one → behalten
- [x] 007 `523d801` docs(rai): replace docs/rai/PLAN.md by the new root PLAN.md → behalten
- [x] 008 `8f8bfe8` docs(rai): merge docs/ into REVIEW.md and delete docs/ → behalten
- [x] 009 `cccd79e` feat(interfaces): add pkg_interfaces with georg_examples_msgs/Countdown → behalten
- [x] 010 `6a28a8c` build(docker_base_image): build pkg_interfaces into the base image → behalten
- [x] 011 `fc73d42` docs(rai): update handover in REVIEW.md → behalten
- [x] 012 `6d7f37a` wip(examples): preserve reference topic and countdown examples → behalten
- [x] 013 `fc37846` docs(rai): record examples handoff and pending gate → behalten
- [x] 014 `e5f7e36` fix(examples): honor final-step cancellation and launch parameters → ändern (Folgeplan)
- [x] 015 `fb267ec` docs(rai): record passing examples runtime gate → behalten
- [x] 016 `c0c49c2` chore(examples): retire superseded ROS templates → behalten
- [x] 017 `6b69088` docs(rai): close phase one with runtime proof → behalten

### P2 · Simulation (30 Commits)

- [x] 018 `326ba22` feat(interfaces): import simulator reset action from Burr → behalten
- [x] 019 `0a328e3` docs(rai): record phase two integration steps → behalten
- [x] 020 `1b3b78c` feat(slam): import simulator worlds from Burr → behalten (Arena in RoboCasa: ISSUES I1b)
- [x] 021 `1d01954` docs(rai): record imported simulator worlds → behalten
- [x] 022 `82ad980` docs(rai): hand off phase two pre-commit findings → behalten
- [x] 023 `c5c02f4` docs(plan): add continuous execution rules → ändern (Folgeplan)
- [x] 024 `7d1e1d8` docs(rai): resume phase two adaptation → behalten
- [x] 025 `321102e` feat(interfaces): import pib pose action for simulated motors → behalten
- [x] 026 `7faac9c` docs(rai): record simulated motor interface dependency → behalten
- [x] 027 `7f53a1d` wip(pib_model): preserve adapted Burr model and simulated motors → behalten (Kommentar „ungeprüft“ in `pib_poses.yaml` prüfen: Posen laut Lenny aus erprobtem Code)
- [x] 028 `97aeeaa` feat(sim): port Burr world geometry and MuJoCo scene tests → behalten (Vorlage: Folgeplan)
- [x] 029 `df69b7a` feat(sim): port planar dynamics and command timeout to ROS-free core → behalten
- [x] 030 `72e1131` feat(sim): port MuJoCo dynamics and lidar backend → behalten
- [ ] 031 `7eb6cac` feat(sim): connect simulated drive, lidars and head camera to ROS
- [ ] 032 `1af1df9` fix(sim): take the world file only from parameters, not from GEORG_MAP_DIR
- [ ] 033 `27c7d74` feat(projectctl): start the stack with profiles mock, sim and real
- [x] 034 `fe57673` docs(rai): record review of codex phase two commits → übersprungen (nur Doku)
- [ ] 035 `a2b9d3a` fix(slam): skip rf2o laser odometry in sim_mode
- [ ] 036 `5057c76` feat(sim): add P2 gate script for a five-place Arena tour
- [x] 037 `7ae0937` docs(rai): record blocked phase two gate on Docker disk error → übersprungen (nur Doku)
- [x] 038 `a7d1aae` docs(rai): note local exclusion of untracked Burr leftovers → übersprungen (nur Doku)
- [x] 039 `6e320f0` docs(agents): list MuJoCo and DeepMind robotics skills → übersprungen (nur Doku)
- [x] 040 `7ca8ba0` docs(rai): record Docker recovery and sim rebuild → übersprungen (nur Doku)
- [x] 041 `f2f3501` docs(rai): record sim build stopped for low memory → übersprungen (nur Doku)
- [x] 042 `9a83912` docs(rai): record E6 approval and sim rebuild start → übersprungen (nur Doku)
- [x] 043 `d7ba0e5` docs(rai): note newer nav2 branch for P3 → übersprungen (nur Doku)
- [x] 044 `7853bbf` docs(rai): record sim rebuild restart → übersprungen (nur Doku)
- [x] 045 `ba6007b` docs(rai): record Docker Desktop crash E7 and targeted rebuild → übersprungen (nur Doku)
- [ ] 046 `e1bee2e` fix(slam): post-date map->odom by 0.5 s to cover publish stalls
- [x] 047 `e63922e` docs(rai): record P2 sim gate and close phase → übersprungen (nur Doku)

### P3 · Sicherheit und Nav2 (20 Commits)

- [x] 048 `e01de54` docs(rai): plan P3 safety and Nav2 → übersprungen (nur Doku)
- [ ] 049 `30dbf18` fix(task_manager): build georg_nav_msgs into the image
- [ ] 050 `ebd9ca3` style(task_manager): ruff format main.py
- [ ] 051 `0301165` feat(task_manager): stay idle without MISSION_ID and terminal
- [ ] 052 `f9e9eea` feat(task_manager): publish heartbeat for the twist_mux lock
- [ ] 053 `5b6578f` feat(drive): block Nav2 in twist_mux when the task manager heartbeat stops
- [x] 054 `bd967e1` docs(rai): handoff after P3.3 → übersprungen (nur Doku)
- [ ] 055 `cb3bbd7` feat(drive): make the twist_limiter input timeout a parameter
- [ ] 056 `2d336cd` fix(task_manager): never wait forever for goal response or cancel (T5)
- [x] 057 `4393314` docs(rai): handoff after P3.5 → übersprungen (nur Doku)
- [ ] 058 `7e7f41f` feat(task_manager): wait for the map pose instead of a fixed 3 s
- [ ] 059 `883c4ad` feat(nav2): navigation_launch.py for every profile, drop AMCL and map_saver
- [ ] 060 `bd138ff` chore(projectctl): drop GEORG_NAV_LAUNCH, Nav2 uses one launch file
- [ ] 061 `166778b` feat(task_manager): mission table and sim-only safety test mission
- [ ] 062 `2f7ae90` feat(projectctl): run command for one-off containers of a profile
- [x] 063 `36151f3` docs(rai): handoff, P3 gate running → übersprungen (nur Doku)
- [ ] 064 `879452b` fix(task_manager): stop safely on SIGINT/SIGTERM (T6)
- [ ] 065 `e7ba88c` test(task_manager): P3 safety gate (docker stop / docker pause)
- [ ] 066 `e0dfb1c` fix(task_manager): safety gate judges braking from the true speed
- [x] 067 `6812e71` docs(rai): record P3 safety gate and close phase → übersprungen (nur Doku)

### P4 · Schnittstellen und Fähigkeiten (18 Commits)

- [x] 068 `e60d44a` docs(rai): plan P4 interfaces and capabilities → übersprungen (nur Doku)
- [ ] 069 `bfd28c0` feat(interfaces): import georg_speech_msgs from pkg_task_manager_burr
- [ ] 070 `df9c291` feat(interfaces): georg_speech_msgs offers Speak and Listen only
- [ ] 071 `c674fcb` refactor(interfaces): move gesture, face follow and old nav actions to pkg_interfaces
- [x] 072 `371e698` docs(rai): P4.1 interfaces done, note legacy pylint debt N7 → übersprungen (nur Doku)
- [ ] 073 `5dad4a0` build(docker_base_image): pin georg_interfaces and pib-backend commits
- [ ] 074 `5b42628` feat(pib_bridge): import pkg_pib_bridge from pkg_task_manager_burr
- [ ] 075 `3cec3f4` refactor(pib_bridge): bring pkg_pib_bridge up to the repo standard
- [x] 076 `2c0701e` docs(rai): P4.3 pib_bridge done → übersprungen (nur Doku)
- [ ] 077 `bba9606` feat(pib_bridge): run in sim and real; projectctl sets PIB_BACKEND_DOMAIN_ID
- [ ] 078 `58429c6` feat(sim): simulated perception and fake pib-backend
- [ ] 079 `6544575` fix(pib_model): start the nodes on Jazzy
- [ ] 080 `1ab096b` test(task_manager): P4 capability gate in the simulation
- [x] 081 `a958e8b` docs(rai): P4.4 sim capabilities and gate result → übersprungen (nur Doku)
- [ ] 082 `b7e953e` fix(task_manager): Gesture fills the PibGesturesInterface fields (T1)
- [ ] 083 `c54e423` refactor(gestures): move gestures and face follow out of pkg_task_manager
- [ ] 084 `b948f98` fix(gestures): start the face follow server, task manager uses its name (G1)
- [x] 085 `2f319ee` docs(rai): record P4 interfaces and capabilities, close phase → übersprungen (nur Doku)

### P5 · Feste Missionen (32 Commits)

- [x] 086 `f18afb1` docs(rai): plan P5 fixed missions → übersprungen (nur Doku)
- [ ] 087 `8bc05d0` feat(interfaces): import georg_task_manager_msgs from pkg_task_manager_burr
- [ ] 088 `08d716d` feat(interfaces): georg_task_manager_msgs only for start, cancel, list, status
- [ ] 089 `5279ec9` feat(task_manager): start, cancel and list missions per service
- [ ] 090 `687cbc8` feat(task_manager): Speak and Listen go through pkg_pib_bridge (N10)
- [x] 091 `15e8fe9` docs(rai): handoff P5 step 4/7 → übersprungen (nur Doku)
- [ ] 092 `7b7df8d` feat(task_manager): one Gesture task for every pib gesture
- [ ] 093 `ef7d5f4` refactor(task_manager): mission files in snake_case (move only)
- [ ] 094 `6ad11fa` feat(task_manager): missions and their tasks on the repo standard
- [x] 095 `fe6c455` docs(rai): handoff P5 step 5/7 → übersprungen (nur Doku)
- [ ] 096 `807bcfe` refactor(task_manager): remove the behaviour-tree task manager (T7)
- [ ] 097 `7497824` refactor(task_manager): remove the nested old copy georg_task_manager/georg_task_manager
- [ ] 098 `30025f4` refactor(task_manager): remove the old navigation (pkg_navigation, georg_nav_msgs)
- [ ] 099 `8adb423` refactor(task_manager): remove pib-audio (S2) and unused image packages
- [x] 100 `19c6e3b` docs(task_manager): README on the template; wiki and extra READMEs removed → übersprungen (nur Doku)
- [ ] 101 `695920a` refactor(task_manager): RobotState only with the fields tasks use
- [ ] 102 `210416b` refactor(task_manager): task and module files in snake_case (move only)
- [ ] 103 `e08916c` refactor(task_manager): Georg as a frozen dataclass, pose tracking apart
- [x] 104 `122a24a` docs(rai): handoff P5 step 6/7, open points N14-N17 → übersprungen (nur Doku)
- [ ] 105 `210b713` chore(pre-commit): duplicate-code hook over the whole repo
- [ ] 106 `b4323e6` refactor(task_manager): speed samples of the safety gate in motion_samples.py
- [ ] 107 `f19d7cc` feat(task_manager): mission gate check_missions and sim mission priority_test
- [x] 108 `efb9c6c` docs(rai): open point N19 (hard pylint limits only enforced through the score) → übersprungen (nur Doku)
- [ ] 109 `c20a9be` fix(task_manager): mission gate allows 900 s per mission
- [ ] 110 `1fbfa63` fix(task_manager): probes import rclpy.node themselves
- [ ] 111 `6f7fb94` fix(task_manager): mission probe stops its spin threads before exiting
- [ ] 112 `d5f3ec0` fix(task_manager): mission gate restarts the task manager before the missions
- [ ] 113 `aba3d31` fix(task_manager): gates wait at most 300 s for Nav2
- [ ] 114 `d26e53f` fix(task_manager): mission probe waits until the restart trigger holds the time
- [ ] 115 `d76a408` fix(task_manager): a mission aborted during its last task reports aborted
- [ ] 116 `b248cc1` test(task_manager): mission gate expects ABORTED then IDLE after the restart
- [x] 117 `57d1749` docs(rai): P5 done – review section, handoff, N10 closed → übersprungen (nur Doku)

### P6 · RAI (18 Commits)

- [x] 118 `b5552be` docs(rai): plan P6 RAI as brain → übersprungen (nur Doku)
- [ ] 119 `8f1bcbc` feat(interfaces): import SetMode and Instruct from pkg_task_manager_burr
- [ ] 120 `0c32454` feat(interfaces): SetMode and Instruct for the agent mode, georg_safety_msgs
- [x] 121 `b204092` docs(rai): handoff P6 step 2/6 → übersprungen (nur Doku)
- [ ] 122 `db2568c` feat(safety): motion gate confirms and logs every motion of the brain (L4)
- [x] 123 `2f1d808` docs(rai): handoff P6 step 3/6 → übersprungen (nur Doku)
- [ ] 124 `bc89499` feat(task_manager): tasks NavigatePlace (L4 confirmed), Detect and Locate
- [ ] 125 `5627f6c` feat(task_manager): RAI agent core – places, whoami, tools, runner
- [x] 126 `eb7b44f` docs(rai): handoff P6 step 5/6 → übersprungen (nur Doku)
- [ ] 127 `3adccdf` fix(task_manager): launch file passes use_sim_time to the node
- [ ] 128 `6241963` feat(task_manager): modes missions and agent, instruct starts a RAI agent run
- [ ] 129 `27b125b` fix(task_manager): agent never drives elsewhere when a place is unknown
- [ ] 130 `48c8eb6` test(task_manager): agent gate check_agent
- [x] 131 `2aa998d` docs(rai): handoff P6 step 6/6 → übersprungen (nur Doku)
- [x] 132 `399c882` docs(task_manager): README with agent mode, services and parameters → übersprungen (nur Doku)
- [ ] 133 `719c236` test(task_manager): agent gate greets at the door before the table
- [ ] 134 `6ff4b38` fix(task_manager): read the world file as UTF-8
- [x] 135 `f30c044` docs(rai): P6 done – review section, handoff, N20–N22 → übersprungen (nur Doku)

### P7 · Wahrnehmung (15 Commits)

- [x] 136 `03ef96f` docs(rai): plan P7 perception for the brain → übersprungen (nur Doku)
- [ ] 137 `7b10473` feat(interfaces): ListObjects – objects Georg has seen, in the map frame
- [ ] 138 `851af96` feat(perception): object memory of everything Georg has seen
- [ ] 139 `16ec9fa` feat(task_manager): agent looks around and remembers – look_around, find_object
- [ ] 140 `7d20788` fix(task_manager): agent uses the perception's English class names
- [ ] 141 `1d07155` feat(sim): sim_perception streams the objects in view on perception/detections
- [ ] 142 `cf87776` test(task_manager): find gate check_find, agent gates probe from the task manager image
- [x] 143 `52a9b09` docs(rai): handoff P7 step 5/5 → übersprungen (nur Doku)
- [ ] 144 `8e0828b` fix(task_manager): agent faces the furniture of a place, stops after finish
- [ ] 145 `8260955` test(task_manager): agent gate accepts Detect or LookAround for seeing
- [ ] 146 `68fbf74` fix(task_manager): probes ask again when a service answer is lost
- [ ] 147 `030efee` fix(task_manager): agent names objects by the furniture they lie on
- [ ] 148 `5968627` test(task_manager): agent gate cancels a drive to the sofa
- [ ] 149 `a1232a5` fix(task_manager): agent drives facing the way, then turns to the furniture
- [x] 150 `c231192` docs(rai): P7 done – review section, N20 partly solved, N24, handoff → übersprungen (nur Doku)

### P8 · Evaluation und Replay (17 Commits)

- [x] 151 `c9ef222` docs(rai): P8 plan, Burr check and model choice → übersprungen (nur Doku)
- [ ] 152 `5d61a88` feat(replay): replay a recording without its SLAM output
- [ ] 153 `1b9d950` feat(projectctl): profile replay – SLAM maps live on a recording
- [ ] 154 `a7e0d76` test(task_manager): agent gates record /merged_scan for replay
- [ ] 155 `6491d9b` test(replay): replay gate check_replay
- [ ] 156 `5ecb685` fix(replay): player waits for SLAM, probe reads /clock best effort
- [x] 157 `9faf2b2` docs(rai): P8 replay done, rai_bench import chain (N25), handoff → übersprungen (nur Doku)
- [ ] 158 `07141d8` feat(perception): perception/forget empties the object memory
- [ ] 159 `b726901` feat(sim): world folder of the sim settable via GEORG_SIM_WORLDS_DIR
- [ ] 160 `e9542f9` feat(eval): rai_bench cases for Georg's agent, compared across models
- [ ] 161 `b3d25f4` feat(eval): night run – sim scenarios in seeded world variants
- [ ] 162 `3a6fcb4` fix(eval): Streamlit view renders runs – pyarrow 17, no usage stats
- [ ] 163 `c55c474` fix(eval): night run waits until the sim listens on sim/set_world
- [ ] 164 `22f5ee6` fix(replay): gate measures the readable span of the recording
- [x] 165 `440d828` docs(eval): README with night run and scenarios → übersprungen (nur Doku)
- [x] 166 `5aa4e07` docs(rai): P8 status – bench results, night run, replay of a failure, N26 → übersprungen (nur Doku)
- [x] 167 `b24726e` docs(rai): P8 done – review section, handoff → übersprungen (nur Doku)

### P9 · Beginn der Exploration (1 Commits)

Beschlossen: selbstständiges Kartieren ist festes Ziel mit Vorrang. Offen: Kriterien für die Explorer-Wahl (N27: Vergleich neu starten).

- [x] 168 `0c290a3` docs(rai): P9 plan, exploration candidates checked → übersprungen (nur Doku)
