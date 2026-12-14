# pkg_task_manager

Runs Python missions, mounted BehaviorTree.CPP missions, and RAI agent instructions.

Owner: giu (maintainer in package.xml) · Status: sim (Nav2, speech via fake pib-backend), robot untested

## Flow

```mermaid
flowchart LR
    S[/start_mission, cancel_mission, list_missions/] --> N(task_manager)
    I[/set_mode, instruct/] --> N
    O[(Ollama on the host)] <--> N
    N --> L[/safety/confirm_motion: pkg_safety/]
    N --> P[/perception/detect, locate_object/]
    N --> M[/mission_status, task_manager/task_events/]
    N <-->|ExecuteTree, RunTask| B(mission_runner)
    N --> H[/vel_locks/task_manager heartbeat/]
    N --> A[/speech/speak, audio/listen: pkg_pib_bridge/]
    N --> G[/pib_gestures_interface, face_follow_interface: pkg_gestures/]
    N --> V[/navigate_to_pose: pkg_nav2/]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
  class AgentMode {
    agent
    is_running : Callable[[], bool]
    max_steps
    mode : str
    runner
    start_run : Callable[..., None]
    on_instruct(request: Instruct.Request, response: Instruct.Response) Instruct.Response
    on_set_mode(request: SetMode.Request, response: SetMode.Response) SetMode.Response
    refuse_instruction(text: str, busy: bool) str
    switch(mode: str, busy: bool) str
  }
  class AgentRunner {
    finish
    log : Callable[[str], None]
    mission_tool : BaseTool | None, NoneType
    report : Callable[[Progress], None]
    robot : Any
    state : Any
    step : int
    tool_lock : lock
    run(agent: Runnable, text: str, max_steps: int) Outcome
    run_task(task: BaseTask) bool
  }
  class AgentTools {
    look_at
    object_classes
    places
    result : Any
    run_task : Callable
    state : Any
    finish(success: bool, summary: str) str
    gesture(name: str) str
    listen(wait_s: float) str
    navigate_to_place(place: str) str
    speak(text: str) str
    tools() list[BaseTool]
    wait(seconds: float) str
  }
  class BaseTask {
    attempts : int
    name : str
    priority
    run(robot: Any, state: Any)* bool
  }
  class DescribeScene {
    topic : str
    run(robot: Any, state: Any) bool
  }
  class Detect {
    class_ids : list
    run(robot: Any, state: Any) bool
  }
  class FaceFollow {
    run(robot, state)
  }
  class FakeClient {
    answers : list
    sent : int
    send_goal_async(goal, feedback_callback)
    wait_for_server(timeout_sec)
  }
  class FakeClock {
    ns : int
    now()
  }
  class FakeFuture {
    add_done_callback(callback)
    done()
    exception()
    result()
    set_exception(exception)
    set_result(result)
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
  class Finish {
    success : bool | None
    summary : str
  }
  class Georg {
    confirm_motion_client : Any
    detect_client : Any
    face_follow_client
    greet_action_client
    list_objects_client : Any
    listen_client
    locate_client
    nav2_action_client
    node
    pose_tracker : str
    speak_client
    spin_client
    start_model_client : Any
    state
    stop_model_client : Any
  }
  class Gesture {
    spec
    run(robot: Any, state: Any) bool
  }
  class GestureLocateObject {
    mode : str
    vx : Optional[float]
    vy : Optional[float]
    vz : Optional[float]
    run(robot, state)
  }
  class GestureSpec {
    gesture : str
    hand : str
    mode : str
    side : str
    target_mm : tuple[float, float, float] | None
  }
  class If {
    branch : list
    cond : Callable[[Any], Any]
    otherwise : list
    then : list
    run(robot: Any, state: Any) bool
  }
  class Known {
    look_at : dict
    object_classes : tuple[str, ...]
    places : dict
  }
  class Leaf {
    resource : str
    task
    run(robot: Georg, state: LeafState) bool
  }
  class LeafState {
    abort_requested : bool
    canceled : Callable[[], bool]
    map_pose : tuple[float, float, float] | None
    refusal : str
  }
  class ListObjects {
    class_ids : list
    run(robot: Any, state: Any) bool
  }
  class Listen {
    text : str | None
    wait_s : float
    run(robot: Any, state: Any) bool
  }
  class Locate {
    goal
    run(robot: Any, state: Any) bool
  }
  class LookAround {
    requester : str
    run(robot: Any, state: Any) bool
  }
  class NavigatePlace {
    requester : str
    spot
    run(robot: Any, state: Any) bool
  }
  class NavigatePose {
    pose : Pose | Callable[[Any], Pose]
    timeout_s : float
    run(robot: Any, state: Any) bool
  }
  class Ok {
    run(robot, state)
  }
  class Outcome {
    name
  }
  class PoseTracker {
    state
    tf_buffer
    tf_listener
    on_map_pose_timer() None
    on_odom(msg: Odometry) None
  }
  class Progress {
    message : str
    outcome : Outcome | None
    step : int
    task : str
    total : int
  }
  class Remember {
    func : Callable[[Any], None]
    run(robot: Any, state: Any) bool
  }
  class Response {
    result
  }
  class RobotState {
    abort_requested : bool
    current_orientation : Optional[Any]
    current_position : tuple[float, float] | None
    detections : list[Any]
    located : Optional[Any]
    map_pose : tuple[float, float, float] | None
    refusal : str
    remembered : list[Any]
    scene_description : str
    scene_sentences : list[str]
    turn_started_s : float
  }
  class SeeingTools {
    look_at : dict
    object_classes : tuple[str, ...]
    places : dict
    run_task : Any
    state : Any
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
  class Speak {
    language : str
    text
    run(robot: Any, state: Any) bool
  }
  class Spot {
    look_at : tuple[float, float] | None
    name : str
    position : tuple[float, float]
  }
  class StartDetection {
    request
    run(robot: Any, state: Any) bool
  }
  class Step {
    failures : int
    log
    on_run : NoneType
    run(robot, state)
  }
  class StepActions {
    client : Any
    requests : list
    finish() None
    send_goal_async(goal: Any, feedback_callback: Any) Any
    wait_for_server(timeout_sec: float) bool
  }
  class StopDetection {
    request
    run(robot: Any, state: Any) bool
  }
  class TaskManager {
    log : Callable[[str], None]
    report : Callable[[Progress], None]
    robot : Any
    state : Any
    request_abort() None
    run(tasks: list[BaseTask]) Outcome
  }
  class TaskManagerNode {
    agent_mode
    heartbeat_pub
    heartbeat_timer
    manager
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
  class TaskPriority {
    name
  }
  class TreeMissions {
    current : NoneType, TreeRun | None
    directory : Path
    events
    known
    lock : lock
    robot
    runner
    tasks
    on_cancel_task(_goal: ServerGoalHandle) CancelResponse
    on_execute_task(goal: ServerGoalHandle) RunTask.Result
    on_task_goal(request: RunTask.Goal) GoalResponse
    run(mission_id: str) Progress
  }
  class TreeRun {
    active : dict[str, str]
    closing : Event
    loop : AbstractEventLoop
    mission_id : str
    run_id : str
  }
  class Wait {
    poll_s : float
    seconds : float
    run(robot: Any, state: Any) bool
  }
  class WaitForPose {
    poll_s : float
    timeout_s : float
    run(robot: Any, state: Any) bool
  }
  AgentTools --|> SeeingTools
  If --|> BaseTask
  DescribeScene --|> BaseTask
  StartDetection --|> BaseTask
  StopDetection --|> BaseTask
  FaceFollow --|> BaseTask
  Gesture --|> BaseTask
  Listen --|> BaseTask
  GestureLocateObject --|> BaseTask
  LookAround --|> BaseTask
  NavigatePlace --|> BaseTask
  NavigatePose --|> BaseTask
  Detect --|> BaseTask
  ListObjects --|> BaseTask
  Locate --|> BaseTask
  Remember --|> BaseTask
  Speak --|> BaseTask
  Wait --|> BaseTask
  WaitForPose --|> BaseTask
  Ok --|> BaseTask
  Step --|> BaseTask
  Georg --> RobotState : state
  Leaf --> BaseTask : task
  AgentMode --* TaskManagerNode : agent_mode
  Finish --* AgentRunner : finish
  TaskManager --* TaskManagerNode : manager
  Georg --* TaskManagerNode : robot
  FakeFuture --* FakeHandle : result_future
  TreeMissions --* TaskManagerNode : trees
  AgentRunner --o AgentMode : runner
  RobotState --o PoseTracker : state
  GestureSpec --o Gesture : spec
  Spot --o NavigatePlace : spot
  TaskPriority --o BaseTask : priority
  TreeRun --o TreeMissions : current
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `start_mission` | `georg_task_manager_msgs/StartMission` | service | starts a mission by id; refused while one runs |
| `cancel_mission` | `georg_task_manager_msgs/CancelMission` | service | aborts the running mission, cancels its goals |
| `list_missions` | `georg_task_manager_msgs/ListMissions` | service | ids and display names |
| `set_mode` | `georg_task_manager_msgs/SetMode` | service | `missions` or `agent`; refused while something runs |
| `instruct` | `georg_task_manager_msgs/Instruct` | service | mode `agent`: starts an agent run (mission id `agent`) |
| `safety/confirm_motion` | `georg_safety_msgs/ConfirmMotion` | client | agent drives only after L4 approved |
| `perception/detect`, `perception/locate_object` | `georg_perception_msgs` | client | Detect, Locate tasks |
| `mission_status` | `georg_task_manager_msgs/MissionStatus` | out, latched | state, current task, step |
| `mission_runner/run_tree` | `btcpp_ros2_interfaces/ExecuteTree` | client | run mounted XML mission |
| `task_manager/run_task` | `georg_task_manager_msgs/RunTask` | action | execute one leaf of the active tree |
| `task_manager/task_events` | `georg_task_manager_msgs/TaskEvent` | out | start and result per leaf and run |
| `vel_locks/task_manager` | `std_msgs/Bool` | out, 5 Hz | heartbeat; silent → twist_mux blocks Nav2 |
| `speech/speak`, `audio/listen` | `georg_speech_msgs` actions | client | Speak, Listen tasks |
| `navigate_to_pose` | `nav2_msgs/NavigateToPose` | client | NavigatePose task (map frame, origin = start spot) |
| `pib_gestures_interface` | `georg_gesture_msgs/PibGesturesInterface` | client | gestures (`tasks/gestures.py`) |
| `/start_model`, `/stop_model` | `datatypes` services | client | camera detection models |

## Parameters

`config/params.yaml`. The node starts idle; nothing moves until `start_mission` or `instruct`.

| Name | Type | Default | Meaning |
|---|---|---|---|
| `mode` | str | `missions` | mode after start |
| `missions_dir` | str | `/missions` | runtime XML path, mounted from `config/missions/` |
| `agent_allowed_missions` | list | `[""]` | XML IDs RAI may run |
| `world_file` | str | `/maps/Arena.yaml` | places of the agent (launch: `/maps/$GEORG_MAP`) |
| `ollama_url` / `llm_model` | str | `http://host.docker.internal:11434` / `qwen3:8b` | LLM |
| `llm_reasoning` / `llm_timeout_s` | bool / float | false / 120.0 | qwen3 thinking; longest LLM answer [s] |
| `agent_max_steps` | int | 30 | LangGraph steps per instruction |
| `agent_writable` / `agent_forbidden` | list | L0 actions / `cmd_vel`, `sim/*` | interfaces the tools may / must never use |

## Run

```bash
./projectctl.bash up sim
docker exec task_manager /ros_entrypoint.sh ros2 service call /start_mission georg_task_manager_msgs/srv/StartMission '{mission_id: parallel_demo}'
# agent: set_mode '{mode: agent}', then instruct '{text: "Fahr zum Tisch"}'
docker run --rm task_manager -c "cd /ws/task_manager && python3 -m pytest -q task_manager"
```
