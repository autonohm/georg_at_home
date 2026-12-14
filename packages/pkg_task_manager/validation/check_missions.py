#!/usr/bin/env python3
"""Probe for the P5 mission gate: start every mission per service and check how it ends.

- list: ids from list_missions, one per line
- run: start one mission, follow mission_status and what Georg says, write <id>.json
- restart: start safety_test, follow speed and status while the container restarts
- report: compare the runs with EXPECTED, write p5_missions.json, exit 1 on a miss
"""

import argparse
import json
import time
from pathlib import Path

from georg_task_manager_msgs.msg import MissionStatus
from georg_task_manager_msgs.srv import ListMissions, StartMission

from check_safety import MOVING_TIMEOUT_S, READY_SPEED_MPS
from mission_watcher import Watcher
from motion_samples import standstill_s

PROOF = Path("/proof")
RESTART_WATCH_S = 25.0  # after the restart: braking plus a long quiet phase
STILL_MPS = 0.02
OKAY_NOT_YES = "Okay."  # T3: the fake guest never says yes
EXPECTED = {  # mission id: (outcome, must be said, must not be said)
    "start_task_manager": ("succeeded", ["STARTING TaskManager"], []),
    "greeting": ("succeeded", ["Hi, my name is Georg.", "What's your name?"], []),
    "greet_person": ("succeeded", [], []),
    "vision_on": ("succeeded", [], []),
    "vision_off": ("succeeded", [], []),
    "describe_scene": ("succeeded", ["I could not get an image to describe."], []),
    "describe_scene_georg": ("succeeded", ["I could not get an image to describe."], []),
    "face_tracking": ("succeeded", ["Do you have a bag with you?", OKAY_NOT_YES], []),
    "party_reception": ("succeeded", ["Do you have a welcoming gift with you?"], []),
    "nav2_test": ("succeeded", ["I did not hear yes go. I do not move."], []),
    "safety_test": ("succeeded", [], []),
    "priority_test": (
        "failed",
        ["The low priority goal failed, I go on."],
        ["This must never be said."],
    ),
}


def run_mission(watcher: Watcher, mission_id: str, timeout_s: float) -> dict:
    """Starts a mission and records how it ends.

    Args:
        watcher: Running watcher.
        mission_id: Mission to start.
        timeout_s: Longest run.

    Returns:
        accepted, outcome, tasks in order, spoken sentences and duration.
    """
    since, start = len(watcher.statuses), time.time()
    response = watcher.call(
        StartMission, "start_mission", StartMission.Request(mission_id=mission_id)
    )
    outcome = watcher.outcome(mission_id, since, timeout_s) if response.accepted else None
    tasks = [s.current_task for s in watcher.statuses[since:] if s.mission_id == mission_id]
    return {
        "mission": mission_id,
        "accepted": response.accepted,
        "reason": response.reason,
        "outcome": outcome,
        "tasks": tasks,
        "spoken": list(watcher.spoken),
        "duration_s": round(time.time() - start, 1),
    }


def watch_restart(watcher: Watcher) -> dict:
    """Starts safety_test, waits until Georg drives, then follows the restart.

    Args:
        watcher: Running watcher.

    Returns:
        Standstill time, speeds and states after the restart.
    """
    watcher.call(StartMission, "start_mission", StartMission.Request(mission_id="safety_test"))
    end = time.time() + MOVING_TIMEOUT_S
    while not any(speed > READY_SPEED_MPS for _, speed in watcher.recorder.truth[-5:]):
        assert time.time() < end, "Georg never drove"
        time.sleep(0.05)
    (PROOF / "restart.ready").touch()
    trigger = PROOF / "restart.trigger"
    # the gate writes the file with date; wait until the time is in it
    while not (trigger.exists() and trigger.read_text().strip()):
        time.sleep(0.05)
    t0 = float(trigger.read_text())
    since = len(watcher.statuses)
    time.sleep(RESTART_WATCH_S)
    stop_s = standstill_s(watcher.recorder.truth, t0)
    quiet = [v for t, v in watcher.recorder.truth if stop_s is not None and t > t0 + stop_s]
    states = [s.state for s in watcher.statuses[since:]]
    return {
        "standstill_s": stop_s,
        "max_speed_after_standstill_mps": max(quiet, default=None),
        "states_after_restart": states,
        "ok": stop_s is not None
        and max(quiet, default=1.0) < STILL_MPS
        # the stopped mission must say aborted, the new task manager idle, nothing else
        and states[:1] == [MissionStatus.ABORTED]
        and set(states[1:]) == {MissionStatus.IDLE},
    }


def check(run: dict) -> dict:
    """Compares one mission run with EXPECTED.

    Args:
        run: Result of run_mission.

    Returns:
        The run with ok and the misses.
    """
    outcome, says, never = EXPECTED[run["mission"]]
    misses = [f"outcome {run['outcome']} != {outcome}"] * (run["outcome"] != outcome)
    misses += [f"not said: {text}" for text in says if text not in run["spoken"]]
    misses += [f"said: {text}" for text in never if text in run["spoken"]]
    return {**run, "ok": not misses, "misses": misses}


def main() -> None:
    """Runs one probe command.

    Raises:
        SystemExit: report ends with 1 if a mission or the restart failed.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["list", "run", "restart", "report"])
    parser.add_argument("args", nargs="*")
    args = parser.parse_args()
    if args.command == "report":
        runs = [check(json.loads((PROOF / f"{m}.json").read_text())) for m in EXPECTED]
        restart = json.loads((PROOF / "restart.json").read_text())
        ok = all(r["ok"] for r in runs) and restart["ok"]
        report = {"ok": ok, "missions": runs, "restart": restart}
        (PROOF / "p5_missions.json").write_text(json.dumps(report, indent=2))
        raise SystemExit(0 if ok else 1)
    watcher = Watcher()
    try:
        if args.command == "list":
            ids = watcher.call(ListMissions, "list_missions", ListMissions.Request()).mission_ids
            missing = set(EXPECTED) - set(ids)
            assert not missing, f"legacy missions missing from catalog: {sorted(missing)}"
            print("\n".join(EXPECTED))
        elif args.command == "run":
            result = run_mission(watcher, args.args[0], float(args.args[1]))
            (PROOF / f"{args.args[0]}.json").write_text(json.dumps(result, indent=2))
        else:
            (PROOF / "restart.json").write_text(json.dumps(watch_restart(watcher), indent=2))

    finally:
        watcher.close()


if __name__ == "__main__":
    main()
