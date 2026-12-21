# Georg – Code Rules for Humans and AI

Applies to everyone: team members, Claude Code, Codex. Goal: **every package can be understood
in 5 minutes – also by someone who does not use AI.** The code explains itself, not a document
next to it. Keep everything short: rather too brief than too long.

Reference package: `packages/pkg_examples`. Templates: `templates/`.

---

## 1. Ground rules

**Top rule: the sim pretends to be the real robot.** It replaces only the hardware drivers
(drive controller, lidars, cameras, pib motors, audio) with the same topics, types, frames,
rates and QoS. Everything above them runs unchanged in sim and on the robot, so no package and
no Lichtblick layout can tell the difference. A `sim_mode` switch may only turn a driver off and
set `use_sim_time`. Sim-only interfaces start with `sim/` and are used only by `validate/` and
tests. Single exception: `GEORG_PERCEPTION=sim_coordinates` answers the perception interfaces
from the sim's object list instead of the camera – opt-in, default `camera`.

1. **Think before coding.** State assumptions. Ask instead of guessing when unclear.
2. **Use existing solutions – always** (section 2). Writing your own is the last resort.
3. **Build modules others can reuse** (section 3).
4. **Nothing "just in case".** No features, parameters, abstractions or special cases nobody
   asked for. A class with a single use needs no interface.
5. **Handle errors only where they can really occur** (timeouts, unreachable goals, missing
   hardware, outside input). No `try/except Exception` "to be safe" – unexpected errors must
   crash loudly. Do not check what the type already guarantees.
6. **Surgical changes.** Touch only what the task needs. No drive-by refactoring. Report dead
   code you find – do not delete it unasked. Other people's packages: adapt, do not rebuild.
7. **Nothing "works" without proof from the simulation** (section 10).
8. **No documents.** No `docs/` folder, no extra Markdown files, no reports in the repo.
   Explanation lives in names, docstrings and the short README. Only exception: a branch plan
   may use `PLAN.md` and `REVIEW.md` in its repo root; both are deleted before the merge.

## 2. Existing packages first

Before writing anything that is not specific to Georg, **research** whether a finished solution
exists: this repo and the pib-backend → standard library and ROS 2 core → established ROS 2
packages (index.ros.org) → maintained GitHub projects (Jazzy support, recent commits, licence).

- Found one: **use it and adapt it** – prefer configuration, then plugins or a wrapper node,
  fork only as a last resort. Pin its version. Name the package in your plan.
- **Ask before building your own** if you are unsure whether a package fits, if several are
  candidates, or if none fits. In an autonomous run, take the package from the table and record
  the decision.

| Task | Use |
|---|---|
| Navigation, path planning, costmaps | **Nav2** |
| SLAM, mapping, localisation on a map | **slam_toolbox** |
| Sensor fusion (odom + IMU + lidar odom) | **robot_localization** |
| Autonomous exploration | **m-explore-ros2** (`explore_lite`) |
| Velocity multiplexing, safety stop | **twist_mux** |
| Arm motion planning, IK, collision checks | **MoveIt 2** (or the pib SDK IK where the team uses it) |
| Hardware control loops, joint controllers | **ros2_control** |
| Coordinate frames | **tf2** |
| Object detection results | **vision_msgs** + the pib-backend YOLO |
| Open-vocabulary detection / segmentation | **rai_perception** (GroundingDINO / Grounded SAM) |
| Point clouds | **PCL** / `pcl_ros`, `sensor_msgs_py` |
| Behaviour trees | **BehaviorTree.CPP** / py_trees |
| LLM agent / planner | **RAI** |
| Recording and replay | **rosbag2** (MCAP) |
| Diagnostics | **diagnostic_updater** / `diagnostic_aggregator` |
| Teleoperation | **teleop_twist_joy** / `teleop_twist_keyboard` |
| Learning from demonstrations, VLA | **LeRobot** |

Not complete – for anything not in it, research first.

## 3. Modular and reusable

- **`core.py` knows nothing about Georg.** No topics, paths or robot constants inside – they
  come in as parameters. The same module then runs in another package, project or without ROS.
- **No hidden dependencies.** No environment variables, file reads or global state inside a
  module. What it needs is in its function signature.
- **Import, never copy.** A second package that needs the same logic imports it. Used by
  several packages → move it into its own package named after what it does (`pkg_geometry`,
  never `utils`). Extract on the **second real use**, not in advance.
- **Talk only through interfaces** from `pkg_interfaces` or standard messages, so any node can
  be plugged in elsewhere.
- Before writing a module, check whether one in this repo already does it (section 2).

## 4. Folder tree (fixed)

```
packages/
├── pkg_interfaces/                   ← ALL .msg/.srv/.action of the project
│   └── georg_<topic>_msgs/           ← ament_cmake, e.g. georg_gesture_msgs
└── pkg_<name>/
    ├── README.md                     ← short, from templates/README_template.md
    ├── Dockerfile
    ├── docker-compose.yaml
    ├── validate/                     ← sim checks: check_<what>.bash/.py and their helpers
    └── <name>/                       ← ament_python, folder name = ROS package name
        ├── package.xml, setup.py, setup.cfg
        ├── resource/<name>           ← empty marker file for ament
        ├── config/params.yaml        ← all parameters with defaults
        ├── launch/<name>.launch.py
        └── <name>/                   ← Python module, same name
            ├── __init__.py           ← empty
            ├── core.py               ← pure logic, NO rclpy
            ├── test_core.py          ← tests right next to the code, without ROS
            └── <task>_node.py        ← thin node, one node per file
```

- **Sub-packages:** a `pkg_<name>` with several parts that are swapped or switched on one by
  one (e.g. `pkg_sim`: worlds, engines, cameras) holds one ROS package per part instead of
  `<name>/`: `pkg_<name>/<part>/` with its own `package.xml`, `config/`, `launch/`, `Dockerfile`
  and container; a group folder is allowed (`sim_engine/mujoco/` = ROS package
  `sim_engine_mujoco`). Every part has its own `README.md` next to its `package.xml` (§12);
  `validate/` stays at the `pkg_<name>` level; its compose file starts the parts as compose
  project `pkg_<name>`. Split only parts that really run alone.
- **One node = one task = one file.** `core.py` over 200 lines → split by topic
  (`core_<topic>.py`), not into subfolders. Each `core_<topic>.py` gets its `test_core_<topic>.py`.
- **Every package has an owner:** the `Owner:` line in the README (checked by pre-commit) and
  `<maintainer>` in `package.xml` (required by ROS). The owner is the contact person – not a
  required reviewer. Never fill in someone else's name. No author lines in single files –
  `git blame` shows who wrote what.
- **Commit scope = package name** (`fix(nav2): …`, `feat(perception): …`), so every owner sees
  changes to their package without notifications: folder "History" on GitHub, or
  `git log --since="1 week" --format="%h %an %ar %s" -- packages/pkg_<name>/`.
- **Names:** `snake_case` for packages and files, `<task>_node.py` for nodes, `PascalCase` for
  classes. No `modules/`, `utils/`, `helpers/`, `misc/`, no `test/` folder.

## 5. File structure (fixed order)

Templates: `templates/core_template.py`, `templates/node_template.py`.

```python
#!/usr/bin/env python3                 # 1. only for executable nodes
"""One sentence: what this file does.  # 2. header: purpose + 3–5 bullets of content

- GraspHandSelector: node that publishes the hand for a grasp
- choose_hand: picks left/right hand from the object position
"""

import ...                             # 3. imports: stdlib → third party incl. ROS → own

NODE_NAME = "grasp_hand_selector"      # 4. constants, unit in name or comment

@dataclass(frozen=True)                # 5. data types (dataclass, Enum)
class GraspChoice: ...

class GraspHandSelector(Node):         # 6. classes, always in this order:
    def __init__(self): ...            #    a) parameters → publishers → subscribers → timers
    def on_object_position(self): ...  #    b) callbacks, named on_<event>
    def choose(self): ...              #    c) public methods
    def _helper(self): ...             #    d) private methods

def choose_hand(...): ...              # 7. public functions
def _distance(...): ...                # 8. private helpers

def main(): ...                        # 9. entry point
if __name__ == "__main__":
    main()
```

- The header lists only the **important** content (max. 5 bullets) – it must not go stale.
- `__init__` only creates things. No logic in it.
- No section-separator comments. At 200 lines the order is enough.

## 6. Function layout

- **One function = one task.** The name says what it does (`compute_grasp_pose`, not
  `process` or `handle`).
- **Type hints** for all parameters and return values.
- **Google docstring** for every public function and class: **every parameter** under `Args:`
  with one sentence on its meaning (and unit), plus `Returns:` and `Raises:` where relevant.
- **Keep it flat:** return early instead of nesting deeply (max. 3 levels).
- Comments explain **why**, not what.

## 7. Hard limits (checked by Pylint, see `.pylintrc`)

| Limit | Value |
|---|---|
| Lines per file | 200 |
| Statements per function | 30 |
| Arguments per function | 5 |
| Branches per function | 8 |
| Nesting depth | 3 |
| Cyclomatic complexity | 8 |
| Duplicated code | max. 5 identical lines across files |
| **Pylint score** | **≥ 9.5** |

Limit exceeded → split or reuse the code. Do **not** work around it with `# pylint: disable`.
Exceptions only with a reason in a comment and in the PR.

## 8. ROS 2 rules (Jazzy)

- **Thin nodes:** read parameters, subscribe/publish, call `core`. Nothing more.
- **Units and axes per REP 103:** metres, radians, seconds; x forward, y left, z up.
- **Frames per REP 105:** `map` → `odom` → `base_footprint` → `base_link`. No invented frames.
- **Time only from the node clock:** `self.get_clock().now()`, never `time.time()`. Always
  respect `use_sim_time` – otherwise the sim breaks while the code looks right.
- **QoS on purpose:** `qos_profile_sensor_data` for sensor streams, reliable for commands and
  state. Mismatched QoS means silently no messages.
- **Never block in a callback:** no `sleep`, no synchronous service call. Use async calls or
  actions. Single-threaded executor unless there is a written reason.
- **Service** only for calls under ~1 s. Longer or cancellable → **action**, error codes as
  constants, not free text.
- **Messages:** standard types first (`geometry_msgs`, `sensor_msgs`, `nav_msgs`,
  `vision_msgs`). No `std_msgs/String` for structured data. Own types only in `pkg_interfaces`.
- **Names:** ROS standard topics keep their usual global names (`/cmd_vel`, `/scan`, `/odom`,
  `/tf`). Own topics, services and actions start with their capability (`perception/detect`,
  `examples/grasp_hand`) – no `/georg` prefix, no further namespaces. Unique node names.
- **Parameters** in `config/params.yaml`, never hard-coded or in the launch file. No absolute
  paths like `/home/<user>/...`.
- **Logging** only via `self.get_logger()`, never `print()`. `throttle_duration_sec` in fast
  callbacks.
- **Safe shutdown:** a node that moves something sends a stop command when it shuts down.
- **Lifecycle nodes** only for hardware drivers, not everywhere.

## 9. Docker

- **One package = one container** (with sub-packages: one per part, §4), container name =
  package name, all on one shared network.
- **Clean stop:** every service has `stop_signal: SIGINT` and `stop_grace_period: 5s`, so
  `docker stop` shuts ROS down like Ctrl+C.
- **`ROS_DOMAIN_ID` always explicit.** 0 = real robot only. Sim and tests use another domain.
- **No configuration baked in:** settings via profiles or `.env`, so the compose file stays the
  same for everyone. Commit `.env.example`, never `.env` (local values and secrets differ per
  machine).
- **Pin versions:** base image with a fixed tag, `git clone` at a fixed commit.
- **Cache-friendly Dockerfiles:** slow layers first (apt, pip, `rosdep` on `package.xml` alone),
  source code last, so a code change rebuilds in seconds. Build on `georg-ros:jazzy`, never on
  another package's image – shared code comes in via `additional_contexts` and is copied in the
  last steps. Apt and pip use BuildKit cache mounts.
- **Starting a container never moves the robot.** Every node starts idle and safe: the task
  manager waits for a start command, nodes that move hardware send a stop on startup.

## 10. Tests and proof

- **Unit tests are required, but only the simulation proves that something works.**
- Every function in `core.py` has at least one test in `test_core.py` next to it. Tests run
  without ROS (`pytest`). No `time.sleep()` – wait for the result with a timeout.
- **Every new capability gets a repeatable sim run** (launch test or scenario). Its scripts
  live in `packages/pkg_<name>/validate/` (`check_<what>.bash` + helpers), never loose in the
  package root.
- **"It works" always comes with proof:** the command that was run and the MCAP that shows it.
  If the sim is not possible, say so explicitly: *"unit-tested only, not in sim"*.
- **MCAP rules:**
  - Record **only the run that proves the claim** (or shows the bug). No recording of every try.
  - Path: `results/<date>/<what_it_proves>.mcap`, e.g. `nav2_stop_on_sigterm.mcap`.
  - **Never delete or overwrite** existing recordings – yours or anyone else's. Low on disk → ask.
  - `results/` is in `.gitignore`. Reports link the path.
- Never delete or weaken tests to make something pass.

## 11. Debugging

1. **Reproduce** – ideally in the sim, recorded as MCAP, so it can be replayed.
2. **Form a hypothesis and check it with tools** – one step at a time, no `print()` everywhere.
3. **Fix the cause, not the symptom** – no `try/except`, no `sleep()` to make it go away.
4. **Add a test** that catches exactly this bug. Remove temporary debug code.

More log output without code changes: `--ros-args --log-level <node>:=debug`.
Permanent `get_logger().debug(...)` lines are fine where they help.

| Question | Tool |
|---|---|
| What happened, in order? | **Lichtblick** with the MCAP |
| How did a value change over time? | **PlotJuggler** |
| Who publishes what, does it arrive? | `ros2 topic echo/hz/info`, `ros2 node info`, `ros2 doctor`, `rqt_graph` |
| Which frame is wrong? | `tf2_tools` (`view_frames`, `tf2_echo`) |
| Which node logs what? | `rqt_console` (filter by node and level) |
| Step through Python code in Docker | **debugpy** + VS Code |
| Where does a process hang or burn CPU? | **py-spy** (no code change) |
| Is the hardware healthy? | **diagnostic_updater** |

## 12. README per package – short

**All READMEs have the same structure** – template `templates/README_template.md`, exactly these
sections in this order:

1. Title + one sentence purpose + owner/status
2. `## Flow` – Mermaid flowchart: topics in → node → topics out
3. `## Classes` – generated class diagram
4. `## Interfaces` – table of topics/services/actions
5. `## Parameters` – table from `config/params.yaml`
6. `## Run` – at most 3 commands

At most 45 lines of text (diagrams do not count). No prose, no tutorials, no history.
pre-commit checks sections and length. The class diagram is generated by
`python3 scripts/update_readme_diagram.py packages/pkg_<name>/<name>` between
`<!-- diagram:start -->` and `<!-- diagram:end -->`. Never edit it by hand.

**Sub-packages (§4):** every part has a README of its own with the sections above (diagram:
`update_readme_diagram.py packages/pkg_<name>/<part>`). `pkg_<name>/README.md` is then only the
overview: title + purpose + owner, `## Parts` (table: link to each part README, one sentence),
`## Flow` of the whole package, `## Run`.

## 13. Skills to use (Claude Code and Codex)

| When | Skill |
|---|---|
| Before a new feature or phase | superpowers `brainstorming`, then `writing-plans` |
| Writing code | superpowers `test-driven-development` |
| A bug | superpowers `systematic-debugging` |
| Before saying "done" | superpowers `verification-before-completion` (with sim proof, section 10) |
| ROS 2 design questions | robotics-agent-skills (`ros2` and its design and testing skills) |
| MuJoCo sim: models, scenes, rendering, debugging | MuJoCo skills (`mujoco-python`, `mujoco-spec-editing`, `mujoco-rendering`, `mujoco-audit`) |
| Arm motion, IK, grasping | DeepMind `motion-planning`, `pick-and-place`, `visual-servoing` |
| Finding objects in a camera image | DeepMind `rgb-object-localization` |
| Camera-to-robot calibration (chest camera) | DeepMind `workspace-calibration` |
| Moving from sim to the real robot | DeepMind `sim2real-gauntlet`, `sim2real-iteration` |
| Dockerfile, compose file, deleting Docker resources | Docker `docker-project-foundations` (new package), `docker-build-strategies`, `docker-compose-patterns`, `docker-destructive-guardrails` (section 9 wins) |
| Review of your own diff | `deslop` (optional) |

Both tools use the same `SKILL.md` format; only the folder differs
(Claude Code: `.claude/skills/`, Codex: `.agents/skills/`).

- **superpowers:** Claude Code `/plugin install superpowers@claude-plugins-official`;
  Codex `/plugins` → search `superpowers` → install.
- **Other skills:** `npx skills add https://github.com/arpitg1304/robotics-agent-skills`
  installs into every agent it finds on the machine (Claude Code and Codex).
- **DeepMind robotics skills** from `google-deepmind/robotics-antigravity-plugin`, **MuJoCo
  skills** from the official MuJoCo repo: copy the skill folders into `~/.claude/skills/` and
  `~/.codex/skills/`. Not for Georg: `so101-bringup`, `i2rt-yam-*`, `fr3-duo-control`
  (other robot arms), `blender-creation`, `share-example`.
- **Docker skills** from `docker/skills`: `npx skills add docker/skills -g --skill
  docker-project-foundations --skill docker-build-strategies --skill docker-compose-patterns
  --skill docker-destructive-guardrails`. Not for Georg: `docker-sandboxes-*`, `docker-agent-*`.
- **No Gemini API key.** Skills that would send images to Gemini: save the image as PNG and look
  at it yourself (Claude Code `Read`, Codex `view_image`). Never create or ask for a
  `GEMINI_API_KEY`.
- **Quality gate:** the same Stop hook runs in both (`.claude/settings.json`,
  `.codex/hooks.json`). Codex asks once to trust it via `/hooks`.

## 14. Workflow for AI agents

1. Split the task into verifiable steps, state the plan briefly – naming the packages you reuse.
2. Per step: small commit (Conventional Commits, scope = package name), run the tests.
3. Before finishing: `pre-commit run --files <changed files>`. Fix only the lines **you**
   changed. After **2 rounds** without success, stop and report the remaining messages.
4. At the end, a **bullet-point report in the chat** (not as a file in the repo): what changed,
   why, which files, **sim proof** (command + MCAP) or "unit-tested only", what is open.
   If the branch has a `REVIEW.md`, the report goes there.
