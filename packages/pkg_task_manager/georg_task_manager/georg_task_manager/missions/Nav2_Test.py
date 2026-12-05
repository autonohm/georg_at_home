from georg_task_manager.tasks.NavigatePose import NavigatePose
from georg_task_manager.tasks.Speak import Speak
from georg_task_manager.tasks.Listen import Listen
from georg_task_manager.tasks.Remember import Remember
from georg_task_manager.tasks.Wait import Wait
from georg_task_manager.tasks.If import If
from georg_task_manager.tasks.ReturnToIdle import ReturnToIdle
from georg_task_manager.tasks.priority import CRITICAL, TaskPriority


# Nav2 test without driving to another place: Georg reads its position in the map frame,
# says x and y, and after "yes go" only turns 90 degrees to the left where it stands.
# Otherwise it does not move.
# Note: if the turn fails, Nav2's recovery may also spin, wait and back up ~30 cm.
#
# Map frame: (0, 0) is the spot where Georg / SLAM was started, x forward, y to the left.


def heard_yes_go(listen):
    # "Yes, go!" -> ["yes", "go"]. Only short answers count, so Georg's own sentence
    # ("... after you say yes go") cannot trigger the turn.
    words = (listen.text or "").lower().replace(",", " ").replace(".", " ").replace("!", " ").split()
    return len(words) <= 4 and "yes" in words and "go" in words


def get_mission():

    print("[MISSION] Nav2 Test started")

    here = {}                                    # position when the mission runs
    confirm = Listen(max_silent_before=60.0)     # waits up to 60 s for someone to speak

    def read_position(state):
        here["pose"] = state.map_pose            # (x, y, yaw_deg) or None
        print(f"[MISSION] Position in map: {here['pose']}")

    return [
        Wait(3.0, TaskPriority.LOW),             # TF buffer needs ~2 s after start to know map -> base_footprint
        Remember(read_position),
    
        If(lambda state: here["pose"] is None,
           then=[Speak("I do not know where I am. Is SLAM running? I do not move.")],
           otherwise=[
               Speak(lambda state: f"I am at x {here['pose'][0]:.1f} and y {here['pose'][1]:.1f} meters. "
                                   "I will turn 90 degrees on the spot after you say yes go"),
               confirm,
               If(lambda state: heard_yes_go(confirm),
                  then=[
                      # CRITICAL: no warning spoken -> mission stops, no turn
                      Speak("Please step back. I am turning now.", priority=CRITICAL),
                      # where Georg stands now (not the announced spot), only the heading changes
                      NavigatePose(lambda state: state.map_pose[0],
                                   lambda state: state.map_pose[1],
                                   lambda state: state.map_pose[2] + 90.0,
                                   timeout_s=30.0),
                  ],
                  otherwise=[Speak("I did not hear yes go. I do not move.")]),
           ]),

        ReturnToIdle(),
    ]
