# pkg_task_manager

This is the Task Manager for the Pib Robot "Georg". It allows the creation of different
tasks, which can be fullfilled in costumized, modular missions by the usage of actions. 
Each task will be fulfilled in sequence and a priority can be assigned.


The priority determines, how the discard of the task is handled by the task manager:

### LOW: 
The task will be discarded after the initial try.

### MID: 
The task will be retried after after a specified amount of time. Another failure will discard the task.

### HIGH: 
The Task will be retried three more times (can be adjusted to the own desire). If the retries are used up, the task will be discarded.
      
### Critical: 
Works the same as the HIGH priority, but instead of just discarding the task, the mission will be stopped after the retries are used up.

# 


# Setup for currently implemented tasks/modules:


## Terminal 1 (for Navigation):

source install/setup.bash

ros2 run navigate_server navigate_action_server --node-name nav_server --action-name nav/navigate

## Terminal 2 (for Drive Tasks):  
source install/setup.bash

ros2 run drive_route_server drive_route_action_server

## Terminal 3 (for Gesture): 
source install/setup.bash

ros2 run pib_gestures_action pib_gestures_server.py 

## If no executable is found:

Execute these terminal commands:
###

cd ~/Task_Manager_Pib/src/pib_gestures_action/modules

chmod +x pib_gestures_client.py

chmod +x pib_gestures_server.py

####

cd ~/Task_Manager_Pib/src/pib_gestures_action/modules/pib_gestures/src/pib_gestures

chmod +x greet_person.py

chmod +x look_at.py

chmod +x point_to.py





## Terminal 4 (for Listen): 
source install/setup.bash

ros2 run voice_assistant listen_action_server

## Terminal 5 (for Task Manager Node):  
source install/setup.bash

ros2 run georg_task_manager task_manager

or

source install/setup.bash

ros2 run georg_task_manager task_manager_bt


## Rendering the BT Mission

source install/setup.bash 

ros2 run georg_task_manager render_mission_bt x

Set x to Mission ID

# Using a pib-backend service as a task

A service from the pib-backend is called in the Task Manager as a ROS 2 service client. The service server stays in the backend container. In the Task Manager container, only the client is created and the request is sent.

### 1. Check the service interface and reachability

Find out the ROS 2 service type, its name, and the request/response fields. For the Speak service, for example:

```bash
ros2 interface show datatypes/srv/PlayAudioFromSpeech
ros2 service list -t
```

The type must be available in the Task Manager container. The base image already includes the pib_backend `datatypes` package.

The container running the service must be up and in the same network as the Task Manager. This is ensured in `docker-compose.yaml`:

```yaml
networks:
  pib-network:
    external: true
    name: pib-network
```

If it does not work automatically, check:

```bash
docker network ls
docker network inspect pib-network --format '{{range .Containers}}{{.Name}} {{end}}'
```

### 2. Add the service type as a package dependency

The package providing the service type must be listed as a dependency in `georg_task_manager/package.xml`:

```xml
<depend>datatypes</depend>
```

This ensures that the Python import is available in the Task Manager. 

### 3. Register the client in the robot interface

Import the generated service type and create the client once when initializing the robot interface in `georg_task_manager/Georg.py`:

```python
from datatypes.srv import PlayAudioFromSpeech

self.speak_service_client = node.create_client(
    PlayAudioFromSpeech,
    "/play_audio_from_speech",
)
```

Use the name under which the server is actually registered. An absolute name such as `/play_audio_from_speech` makes sense if the server lives outside the robot namespace; relative names are completed with the client's namespace.

### 4. Implement the task as a `BaseTask`

Create a file under `georg_task_manager/tasks/`. The task receives the robot interface and the state in `run`, sets the request fields according to the service interface, and waits for the response using `wait_for_service_result`:

```python
from .base import BaseTask
from .timeout_watcher import wait_for_service_result
from .priority import TaskPriority
from datatypes.srv import PlayAudioFromSpeech


class Speak(BaseTask):
    def __init__(self, text: str, priority=TaskPriority.LOW):
        super().__init__("Speak", priority)
        self.text = text

    async def run(self, robot, state):
        request = PlayAudioFromSpeech.Request()
        request.speech = self.text
        request.gender = "M1"
        request.language = "de"
        request.join = True

        response = await wait_for_service_result(
            robot.speak_service_client,
            request,
            timeout=60.0,
            abort_check=lambda: getattr(state, "abort_requested", False),
        )
        return response is not None
```

Adapt the client attribute, request fields, and timeout to the respective service.

`wait_for_service_result` waits for a limited time for the service to become available and for the result. It returns `None` if the service is missing, on timeout, on abort, or on a service error.

Return `True` on success and `False` on failure, so that the Task Manager can apply the configured task priority and retry logic. If the response contains a success field, evaluate it as well.

### 5. Add the task to a mission

Import the task in a mission and insert it into the task list at the desired position. A mission that only speaks returns a list with exactly one task:

```python
from georg_task_manager.tasks.Speak import Speak


def get_mission():
    return [Speak("Hallo, ich bin Georg.")]
```

Also register the mission in the mission selector and select its ID via `MISSION_ID`. For the existing Speak-only mission, the ID is `3`.

### 6. Test the service and the task separately

First check that the backend container is running and that the service is visible in the ROS network:

```bash
ros2 service list -t | grep play_audio_from_speech
```

Test the service independently of the Task Manager with a direct call:

```bash
ros2 service call /play_audio_from_speech \
  datatypes/srv/PlayAudioFromSpeech \
  "{speech: 'Hallo, ich bin Georg.', gender: 'M1', language: 'de', join: true}"
```

If this call works, start the Task Manager with the appropriate mission ID.

If the service is not visible, check in this order:

1. ROS network (`pib-network`)
2. `ROS_DOMAIN_ID`
3. Service name
4. Availability of the generated service interface in the Task Manager container

# Conditional branching with `If`

A mission is a list that is built once, before it starts. A plain Python `if` inside `get_mission()` is therefore evaluated too early: values that are only known during the mission (e.g. a recognized name) are not available yet.

The `If` task (`georg_task_manager/tasks/If.py`) solves this. Its condition is evaluated when the task is reached, and the chosen branch is inserted at the front of the task queue, so the tasks of the branch run next. Priorities, retries and abort work as usual for tasks inside a branch.

```python
If(cond, then=[...], otherwise=[...])
```

- `cond`: function (or lambda) that receives `state` and returns `True` or `False`. It may also be `async`.
- `then`: list of tasks that run if the condition is true.
- `otherwise`: optional list of tasks that run if the condition is false.
- Branches may contain further `If` tasks.

Always pass the condition as a lambda or function. A ready-made value like `name is not None` is evaluated when the mission is built, not when it runs; `If` rejects it with a `TypeError` when the mission is built.

If the condition raises an exception, the `If` task fails: no branch runs and the mission continues with the next task.

### Example

```python
from georg_task_manager.tasks.If import If
from georg_task_manager.tasks.Speak import Speak
from georg_task_manager.tasks.Listen import Listen, extract_name
from georg_task_manager.tasks.Remember import Remember


def get_mission():
    ask_name = Listen()
    name = None

    def store_name(state):
        nonlocal name
        name = extract_name(ask_name.text)

    return [
        Speak("What's your name?"),
        ask_name,
        Remember(store_name),

        # evaluated after Remember has run, so name is already set
        If(lambda state: name is not None,
           then=[Speak(lambda state: f"Nice to meet you {name}!")],
           otherwise=[Speak("Sorry, I did not understand your name.")]),

        Speak("Please follow me to the living room."),
    ]
```

The `If` task is only supported by the default Task Manager (`task_manager`), not by the behavior tree variant (`task_manager_bt`).

# Navigation with Nav2: `NavigatePose`

`NavigatePose(x, y, yaw_deg)` sends a goal to Nav2 (`navigate_to_pose`) and returns `True` only
when Nav2 reports the goal as **reached**. Nav2 plans, drives and avoids obstacles by itself.

> [!IMPORTANT]
> Nav2 has not run on the real robot yet; the robot-ready Nav2 is on branch `pkg_nav2`
> (`packages/pkg_nav2/ROBOT_TEST.md`). First drives: joystick in hand, it overrides Nav2.
> Stopping or killing the task manager does **not** stop Nav2 (`Ctrl+C` cancels the goal,
> `docker stop` does not). Stop all Nav2 goals:
> `ros2 service call /navigate_to_pose/_action/cancel_goal action_msgs/srv/CancelGoal "{}"`

```python
from georg_task_manager.tasks.NavigatePose import NavigatePose
from georg_task_manager.tasks.priority import CRITICAL

NavigatePose(1.5, 0.0, priority=CRITICAL),   # 1.5 m forward, stop the mission if not reached
NavigatePose(1.5, 1.0, yaw_deg=90.0),        # 1 m left of that, turned 90 degrees left
NavigatePose(0.0, 0.0, timeout_s=120.0),     # back to the start spot
```

**Coordinates** (`map` frame of SLAM):
- `(0, 0)` = where Georg / SLAM was started; x forward, y left, `yaw_deg` counter-clockwise.
- Goals are measured from that start spot, **not** from the previous goal. Restarting SLAM moves `(0, 0)`.
- Current position: `state.map_pose` = `(x, y, yaw_deg)`, `None` without SLAM.
- Places from the map YAML (`NavigateObject` / `NavigateRoom`) are not in this frame; don't mix them with `NavigatePose`.

**Not reached** (no path, blocked, timeout, `Ctrl+C`): with `LOW` the next task starts where
Georg is now. Use `CRITICAL` if the rest of the mission depends on the goal.

**Run:** start the stack first (`./projectctl.bash up`), the task manager joins its network
`georg_pib-network`. Rebuild after every mission change:

```bash
cd packages/pkg_task_manager
docker compose build
docker compose run --rm -e MISSION_ID=9 task_manager
```

**Test mission 9** ([missions/Nav2_Test.py](georg_task_manager/georg_task_manager/missions/Nav2_Test.py)):
Georg says its x and y and, only after someone says "yes go", turns 90 degrees on the spot.
Otherwise it does not move.

`navigate_to_pose not available` in the log: Nav2 not running or not in the same network.
