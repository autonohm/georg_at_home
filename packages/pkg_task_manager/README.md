# pkg_task_manager

Runs Georg's fixed missions: task lists with priorities, started and cancelled per service.

Owner: giu (maintainer in package.xml) · Status: sim (Nav2, speech via fake pib-backend), robot untested

## Flow

```mermaid
flowchart LR
    S[/start_mission, cancel_mission, list_missions/] --> N(task_manager)
    N --> M[/mission_status/]
    N --> H[/vel_locks/task_manager heartbeat/]
    N --> A[/speech/speak, audio/listen: pkg_pib_bridge/]
    N --> G[/pib_gestures_interface, face_follow_interface: pkg_gestures/]
    N --> V[/navigate_to_pose: pkg_nav2/]
```

## Classes

<!-- diagram:start -->
```mermaid
classDiagram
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
  class Georg {
    face_follow_client
    greet_action_client
    listen_client
    nav2_action_client
    node
    speak_client
    start_model_client
    state
    stop_model_client
    tf_buffer
    tf_listener
    on_map_pose_timer() None
    on_odom(msg: Odometry) None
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
  class Listen {
    text : str | None
    wait_s : float
    run(robot: Any, state: Any) bool
  }
  class NavigatePose {
    pose : Pose | Callable[[Any], Pose]
    timeout_s : float
    run(robot: Any, state: Any) bool
  }
  class Outcome {
    name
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
    bell_recognized : bool
    current_orientation : NoneType
    current_position : NoneType
    current_task : str
    emergency_stop : bool
    found_guest : bool
    found_seat : bool
    greeted_guest_arm : bool
    greeted_guest_voice : bool
    identified_guest : bool
    identified_seat : bool
    is_greeting_guest : bool
    is_identifying_guest : bool
    is_identifying_seat : bool
    is_listening_bell : bool
    is_presenting_seat_arm : bool
    is_presenting_seat_voice : bool
    is_searching_seat : bool
    map_pose : NoneType, tuple
    mission_finished : bool
    mission_running : bool
    moving_to_door : bool
    moving_to_seat : bool
    position_door
    position_seat
    presented_seat_arm : bool
    presented_seat_voice : bool
    reached_door : bool
    reached_seat : bool
    searching_door : bool
    vector_guest
    vector_seat
  }
  class Speak {
    language : str
    text
    run(robot: Any, state: Any) bool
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
    heartbeat_pub
    heartbeat_timer
    manager
    mission_id : str
    mission_thread : threading.Thread | None
    robot
    status_pub
    is_running() bool
    on_cancel_mission(request: CancelMission.Request, response: CancelMission.Response) CancelMission.Response
    on_heartbeat_timer() None
    on_list_missions(_request: ListMissions.Request, response: ListMissions.Response) ListMissions.Response
    on_progress(progress: Progress) None
    on_start_mission(request: StartMission.Request, response: StartMission.Response) StartMission.Response
    publish_status(state: int, progress: Progress) None
    stop() None
  }
  class TaskPriority {
    name
  }
  class Vector2D {
    x : float
    y : float
  }
  class Vector3D {
    x : float
    y : float
    z : float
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
  DescribeScene --|> BaseTask
  FaceFollow --|> BaseTask
  Gesture --|> BaseTask
  If --|> BaseTask
  Listen --|> BaseTask
  GestureLocateObject --|> BaseTask
  NavigatePose --|> BaseTask
  Remember --|> BaseTask
  Speak --|> BaseTask
  Wait --|> BaseTask
  StartDetection --|> BaseTask
  StopDetection --|> BaseTask
  WaitForPose --|> BaseTask
  Step --|> BaseTask
  RobotState --> Vector2D : position_door
  RobotState --> Vector2D : position_seat
  RobotState --> Vector3D : vector_guest
  RobotState --> Vector3D : vector_seat
  Georg --* TaskManagerNode : robot
  RobotState --* Georg : state
  TaskManager --* TaskManagerNode : manager
  FakeFuture --* FakeHandle : result_future
  GestureSpec --o Gesture : spec
  TaskPriority --o BaseTask : priority
```
<!-- diagram:end -->

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `start_mission` | `georg_task_manager_msgs/StartMission` | service | starts a mission by id; refused while one runs |
| `cancel_mission` | `georg_task_manager_msgs/CancelMission` | service | aborts the running mission, cancels its goals |
| `list_missions` | `georg_task_manager_msgs/ListMissions` | service | ids and display names |
| `mission_status` | `georg_task_manager_msgs/MissionStatus` | out, latched | state, current task, step |
| `vel_locks/task_manager` | `std_msgs/Bool` | out, 5 Hz | heartbeat; silent → twist_mux blocks Nav2 |
| `speech/speak`, `audio/listen` | `georg_speech_msgs` actions | client | Speak, Listen tasks |
| `navigate_to_pose` | `nav2_msgs/NavigateToPose` | client | NavigatePose task (map frame, origin = start spot) |
| `pib_gestures_interface` | `georg_gesture_msgs/PibGesturesInterface` | client | gestures (`tasks/gestures.py`) |
| `/start_model`, `/stop_model` | `datatypes` services | client | camera detection models |

Priorities: LOW dropped on failure, MID retried after the next task, HIGH retried at once
(3×), CRITICAL like HIGH but fails the mission. Missions: `mission_selector.py`.
Conditions that depend on earlier answers: `If(lambda state: ..., then=[...], otherwise=[...])`.

## Parameters

None. The node starts idle; nothing moves until `start_mission`.

## Run

```bash
./projectctl.bash up sim
docker exec task_manager bash -c "source /ws/install/setup.bash && ros2 service call /start_mission georg_task_manager_msgs/srv/StartMission '{mission_id: nav2_test}'"
docker run --rm --entrypoint bash task_manager -c "source /ws/install/setup.bash && cd /ws/georg_task_manager && python3 -m pytest -q georg_task_manager"
```
