# pkg_task_manager

Starts a predefined XML mission or lets the RAI agent choose tools for an instruction.

Owner: Lenny Kossyk · Status: unit-tested only, not in sim (XML-only rebuild)

- `missions` → `start_mission` → [XML runner](../pkg_mission_runner/README.md). `agent` → `instruct` → Ollama and RAI.
- [Safety](../pkg_safety/README.md) monitors both processes’ heartbeats. `safety/motion_decisions` explains refused requests.

## Flow

```mermaid
flowchart LR
    S[/start_mission, cancel_mission, list_missions/] --> N(task_manager)
    I[/task_manager/set_mode, instruct/] --> N
    O[(Ollama on the host)] <--> N
    N -->|ExecuteTree| B(mission_runner)
    B -->|places/get_pose| N
    N --> M[/mission_status/]
    N --> H[/task_manager/heartbeat: pkg_safety/]
    N -->|agent| A[/speech, listen, gestures, navigate_to_pose, spin, perception/]
    F[/safety/motion_decisions/] -->|why a drive stopped| N
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class AgentMode {
    agent
    is_running
    max_steps
    mode : str
    runner
    start_run
    on_instruct(request: Instruct.Request, response: Instruct.Response) Instruct.Response
    on_set_mode(request: SetMode.Request, response: SetMode.Response) SetMode.Response
    refuse_instruction(text: str, busy: bool) str
    switch(mode: str, busy: bool) str
  }
  class AgentRunner {
    finish
    log : Callable[[str], None]
    mission_tool : BaseTool | None
    report : Callable[[Progress], None]
    state : Any
    step : int
    tool_lock : lock
    run(agent: Runnable, text: str, max_steps: int) Outcome
    run_step(name: str, step: Callable[[], Awaitable[Any]]) Any
  }
  class AgentTools {
    look_at
    object_classes
    perception : Any
    places
    result : Any
    robot : Any
    run_step : Any
    finish(success: bool, summary: str) str
    gesture(name: str) str
    listen(wait_s: float) str
    navigate_to_place(place: str) str
    speak(text: str) str
    tools() list[BaseTool]
    wait(seconds: float) str
  }
  class DroppedRunner {
    online : bool
    send_goal_async(_goal: Any) FakeFuture
    server_is_ready() bool
  }
  class FakeClient {
    answers : list
    sent : int
    send_goal_async(goal, feedback_callback)
    wait_for_server(timeout_sec)
  }
  class FakeFuture {
    add_done_callback(callback)
    done()
    exception()
    result()
    set_exception(exception)
    set_result(result)
  }
  class FakeGeorg {
    calls : list
    clock_s : float
    refuse : str
    state
    drive(pose)
    now_s()
    refusal_since(_start_s)
    speak(text, _language)
    spin(angle_rad)
  }
  class FakeHandle {
    accepted : bool
    cancel_answers : bool
    cancel_calls : int
    result_future
    cancel_goal_async()
    get_result_async()
  }
  class FakeLLM {
    replies : list
    bind_tools(_tools)
  }
  class FakePerception {
    remembered : list
    list_objects(class_ids)
  }
  class Finish {
    request_id : str
    success : bool | None
    summary : str
  }
  class Georg {
    drive_client
    gesture_client
    listen_client
    node
    pose_tracker
    speak_client
    spin_client
    state
    drive(pose: tuple[float, float, float]) bool
    gesture(gesture: str, side: str, mode: str) bool
    listen(wait_s: float) str | None
    now_s() float
    on_decision(msg: MotionDecision) None
    refusal_since(start_s: float) str
    speak(text: str, language: str) bool
    spin(angle_rad: float) bool
    wait(seconds: float) bool
  }
  class Known {
    look_at : dict
    object_classes : tuple[str, ...]
    places : dict
  }
  class Outcome {
    name
  }
  class Perception {
    aborted : Callable[[], bool]
    detect_client
    list_client
    locate_client
    detect() list[SeenObject] | None
    list_objects(class_ids: tuple[str, ...]) list[SeenObject] | None
    locate(class_id: str) SeenObject | None
  }
  class PlacePose {
    known
    node
    state
    on_get_pose(request: GetPlacePose.Request, response: GetPlacePose.Response) GetPlacePose.Response
  }
  class PoseTracker {
    state : Any
    tf_buffer
    tf_listener
    on_map_pose_timer() None
  }
  class Progress {
    message : str
    outcome : Outcome | None
    step : int
    task : str
    total : int
  }
  class Response {
    result
    status : int
  }
  class RobotState {
    abort_requested : bool
    map_pose : tuple[float, float, float] | None
    refusal : tuple[float, str]
  }
  class SeeingTools {
    look_at : dict
    object_classes : tuple[str, ...]
    perception : Any
    places : dict
    robot : Any
    run_step : Any
    detect_objects() str
    find_object(class_id: str) str
    locate_object(class_id: str) str
    look_around() str
  }
  class SeenObject {
    class_id : str
    stamp_s : float
    x : float
    y : float
  }
  class TaskManagerNode {
    agent_mode
    heartbeat_pub
    heartbeat_timer
    mission_id : str
    mission_thread : threading.Thread | None
    robot
    status_pub
    trees
    is_running() bool
    on_cancel_mission(request: CancelMission.Request, response: CancelMission.Response) CancelMission.Response
    on_heartbeat_timer() None
    on_list_missions(_request: ListMissions.Request, response: ListMissions.Response) ListMissions.Response
    on_progress(progress: Progress) None
    on_start_mission(request: StartMission.Request, response: StartMission.Response) StartMission.Response
    run_tree(mission_id: str) None
    start_run(mission_id: str, target: Callable[..., Any]) None
    stop() None
  }
  class TreeMissions {
    canceled : Callable[[], bool]
    directory : Path
    runner
    run(mission_id: str, request_id: str) Progress
  }
  AgentTools --|> SeeingTools
  AgentMode --* TaskManagerNode : agent_mode
  Finish --* AgentRunner : finish
  Georg --* TaskManagerNode : robot
  RobotState --* Georg : state
  PoseTracker --* Georg : pose_tracker
  FakeFuture --* FakeHandle : result_future
  TreeMissions --* TaskManagerNode : trees
  AgentRunner --o AgentMode : runner
  Known --o PlacePose : known
  RobotState --o PlacePose : state
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `start_mission` / `cancel_mission` / `list_missions` | `georg_task_manager_msgs` | service | XML missions by id; one at a time |
| `task_manager/set_mode` / `instruct` | `georg_task_manager_msgs` | service | `missions` or `agent`; instruct starts an agent run |
| `places/get_pose` | `georg_task_manager_msgs/GetPlacePose` | service | goal and turn for a named place (DriveTo block) |
| `mission_runner/run_tree` | `btcpp_ros2_interfaces/ExecuteTree` | client | runs one mission file |
| `mission_status` | `georg_task_manager_msgs/MissionStatus` | out, latched | state, current step, outcome |
| `task_manager/heartbeat` | `std_msgs/Empty` | out, 5 Hz | silent 0.5 s → pkg_safety blocks Nav2 |
| `safety/motion_decisions` | `georg_safety_msgs/MotionDecision` | in | last refusal = reason a drive stopped |
| `speech/speak`, `audio/listen`, `pib_gestures_interface`, `navigate_to_pose`, `spin` | actions | client | agent tools |
| `perception/detect`, `perception/locate_object`, `perception/list_objects` | `georg_perception_msgs` | client | agent tools |

## Parameters

[params.yaml](task_manager/config/params.yaml) · Starts idle and waits for `start_mission` or `instruct`.

| Name | Type | Default | Meaning |
|---|---|---|---|
| `mode` | str | `missions` | mode after start |
| `missions_dir` | str | `/missions` | XML missions, mounted from `pkg_mission_runner/mission_runner/config/missions/` |
| `agent_allowed_missions` | list | `[""]` | XML IDs RAI may run |
| `world_file` | str | `/maps/Arena.yaml` | places of the agent (launch: `/maps/$GEORG_MAP`) |
| `ollama_url` / `llm_model` | str | `http://host.docker.internal:11434` / `qwen3:8b` | LLM |
| `llm_reasoning` / `llm_timeout_s` | bool / float | false / 120.0 | qwen3 thinking; longest LLM answer [s] |
| `agent_max_steps` | int | 30 | LangGraph steps per instruction |
| `agent_writable` / `agent_forbidden` | list | the tools' actions / `cmd_vel`, `sim/*` | interfaces the tools may / must never use |

## Run

```bash
./projectctl.bash up sim
docker exec task_manager /ros_entrypoint.sh ros2 service call /start_mission georg_task_manager_msgs/srv/StartMission '{mission_id: greeting}'
docker run --rm task_manager bash -c "cd /ws/task_manager && python3 -m pytest -q task_manager"
```
